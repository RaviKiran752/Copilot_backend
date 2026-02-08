
# FastAPI Service
import logging
import os
import json
import uvicorn
from contextlib import asynccontextmanager
from typing import Dict, Any, List
from datetime import datetime
from dotenv import load_dotenv

# Load env from backend root (../../.env)
env_path = os.path.join(os.path.dirname(__file__), '../../.env')
load_dotenv(env_path)


from fastapi import FastAPI, HTTPException

# try-except for LangGraph
try:
    from langgraph.graph import StateGraph, END
    HAS_LANGGRAPH = True
except ImportError:
    HAS_LANGGRAPH = False
    class StateGraph: pass # Mock
    END = "END"

# Import Agents
from agents.core_agents import DemandSurgeAgent, ChargerUptimeAgent, InventoryAgent, ErrorPatternAgent
from agents.context_agents import RSSAgent, ContextRetriever

# Import Shared Models
# Note: In production you'd package shared correctly, here we assume it's in path
import sys
sys.path.append(os.path.join(os.path.dirname(__file__), '../'))
from shared.models import AgentStateModel, OrchestrationRequest

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("PredictionService")

# ============================================================================
# STATE & AGENTS
# ============================================================================

from typing import TypedDict, Annotated
import operator

class AgentState(TypedDict):
    station_data: List[Dict[str, Any]]
    soc_data: List[Dict[str, Any]]
    timestamp: str
    demand_analysis: Dict[str, Any]
    uptime_analysis: Dict[str, Any]
    inventory_analysis: Dict[str, Any]
    rss_context: Dict[str, Any]
    db_context: Dict[str, Any]
    reasoning: str

# Initialize Agents
demand_agent = DemandSurgeAgent()
uptime_agent = ChargerUptimeAgent()
inventory_agent = InventoryAgent()
error_agent = ErrorPatternAgent()
rss_agent = RSSAgent()
context_agent = ContextRetriever()

# ============================================================================
# GRAPH NODES
# ============================================================================

def node_demand(state: Dict) -> Dict:
    logger.info("Executing Demand Node")
    analysis = demand_agent.analyze(state.get('station_data', []))
    recs = demand_agent.recommend_reroute(analysis)
    return {"demand_analysis": analysis, "reroute_recommendations": recs}

def node_uptime(state: Dict) -> Dict:
    logger.info("Executing Uptime Node")
    analysis = uptime_agent.analyze(state.get('soc_data', []))
    return {"uptime_analysis": analysis}

def node_inventory(state: Dict) -> Dict:
    logger.info("Executing Inventory Node")
    analysis = inventory_agent.infer_inventory(state.get('station_data', []), state.get('soc_data', []))
    return {"inventory_analysis": analysis}

def node_rss(state: Dict) -> Dict:
    logger.info("Executing RSS Node (Context Learning)")
    context = rss_agent.fetch_context()
    return {"rss_context": context}

def node_context(state: Dict) -> Dict:
    logger.info("Executing DB Context Node (Context Learning)")
    
    # Debug State
    st_data = state.get('station_data', [])
    logger.info(f"Context Node State Keys: {list(state.keys())}")
    logger.info(f"Station Data Count: {len(st_data)}")
    
    # Robust ID extraction
    sids = []
    for s in st_data:
        sid = s.get('stationID') or s.get('station_id') or s.get('id')
        if sid:
            sids.append(sid)
            
    history = context_agent.fetch_history(sids)
    return {"db_context": history}

# Initialize Bedrock
import boto3
import botocore
try:
    bedrock = boto3.client("bedrock-runtime", region_name="us-west-2")
except Exception as e:
    logger.error(f"Failed to init Bedrock: {e}")
    bedrock = None

def call_bedrock_reasoning(prompt: str) -> str:
    """Call Bedrock for reasoning"""
    if not bedrock:
        return "Reasoning unavailable (Bedrock client failed)."
    try:
        body = {
            "anthropic_version": "bedrock-2023-05-31",
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": 1000,
            "temperature": 0.5
        }
        
        response = bedrock.invoke_model(
            modelId="anthropic.claude-3-sonnet-20240229-v1:0",
            body=json.dumps(body)
        )
        result = json.loads(response["body"].read())
        return result["content"][0]["text"]
    except (botocore.exceptions.ClientError, botocore.exceptions.NoCredentialsError) as e:
        logger.warning(f"Bedrock credentials error: {e}")
        return "Reasoning unavailable (AWS Credentials missing)."
    except Exception as e:
        logger.error(f"Bedrock reasoning error: {e}")
        return "Reasoning system error."

def node_reasoning(state: Dict) -> Dict:
    logger.info("Executing Reasoning Node")
    
    # Format Context properly
    db_context = state.get('db_context', {}).get('history', {})
    rss_context = state.get('rss_context', {}).get('news', [])
    demand_analysis = state.get('demand_analysis', {})
    
    prompt = f"""
    You are the Operations Copilot. 
    Analyze the following real-time data to provide a strategic recommendation.
    
    CRITICAL INSTRUCTION:
    - Compare stations based on CONGESTION vs SWAP RATE vs INVENTORY.
    - If a station has low congestion but also low swap rate (meaning untrusted/slow), prefer a slightly busier station with high swap rate (reliable).
    - Use the Historical DB Data to judge reliability.
    - ONLY discuss the stations listed in the 'Demand/Congestion Analysis' or 'Historical DB Context'. 
    - DO NOT INVENT STATION NAMES (like 'Station 47B'). Only use IDs provided (e.g., 'S01', 'P0249').
    
    1. Demand/Congestion Analysis: 
    {json.dumps(demand_analysis, indent=2)}
    
    2. Historical DB Context (Swap Rates & Reliability): 
    {json.dumps(db_context, indent=2)}
    
    3. External News (Grid/Power): 
    {json.dumps(rss_context, indent=2)}
    
    Provide:
    1. The Best Station choice.
    2. Why you chose it (citing specific data points like swap rate vs congestion).
    3. Any stations to avoid.
    """
    
    reasoning = call_bedrock_reasoning(prompt)
    return {"reasoning": reasoning}


# ============================================================================
# BUILD GRAPH
# ============================================================================

app_graph = None

if HAS_LANGGRAPH:
    def build_graph():
        workflow = StateGraph(AgentState)
        workflow.add_node("demand", node_demand)
        workflow.add_node("uptime", node_uptime)
        workflow.add_node("inventory", node_inventory)
        workflow.add_node("rss", node_rss)
        workflow.add_node("context", node_context)
        workflow.add_node("reasoning", node_reasoning)
        workflow.add_node("dispatcher", lambda x: x)
        workflow.set_entry_point("dispatcher")
        workflow.add_edge("dispatcher", "demand")
        workflow.add_edge("demand", "uptime")
        workflow.add_edge("uptime", "inventory")
        workflow.add_edge("inventory", "rss")
        workflow.add_edge("rss", "context")
        workflow.add_edge("context", "reasoning")
        workflow.add_edge("reasoning", END)
        return workflow.compile()
    try:
        app_graph = build_graph()
    except Exception as e:
        logger.error(f"Graph build failed: {e}")
        HAS_LANGGRAPH = False

# ============================================================================
# FASTAPI APP
# ============================================================================

app = FastAPI(title="Prediction Service", version="2.0")

@app.get("/health")
def health():
    return {"status": "healthy", "service": "prediction_service", "langgraph_enabled": HAS_LANGGRAPH}

@app.post("/orchestrate")
async def orchestrate(request: OrchestrationRequest):
    """Run full analysis"""
    logger.info("Received orchestration request")
    logger.info(f"PAYLOAD: {json.dumps(request.station_data, default=str)}")
    
    initial_state = {
        "station_data": request.station_data,
        "soc_data": request.soc_data,
        "timestamp": datetime.utcnow().isoformat()
    }
    
    if HAS_LANGGRAPH and app_graph:
        logger.info("Running via LangGraph")
        result = await app_graph.ainvoke(initial_state)
        return result
    else:
        logger.info("Running via Manual Fallback (LangGraph missing)")
        # Manual Orchestration (Simulate Parallelism or just sequential)
        state = initial_state
        state.update(node_demand(state))
        state.update(node_uptime(state))
        state.update(node_inventory(state))
        state.update(node_rss(state))
        state.update(node_context(state))
        state.update(node_reasoning(state))
        return state

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8001)
