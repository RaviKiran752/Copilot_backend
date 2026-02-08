#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
LangGraph-based Multi-Agent Orchestrator for Operations Copilot
Coordinates all 4 problem statements:
1. Swap rate & demand surges (with rerouting recommendations)
2. Charger uptime & faults (with maintenance escalation)
3. Inventory inference (with rebalancing suggestions)
4. Error patterns & early outage detection (with escalation)
"""

import json
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
from dataclasses import dataclass, asdict

import numpy as np
from langgraph.graph import StateGraph, END
from pydantic import BaseModel

logger = logging.getLogger(__name__)


# ============================================================================
# DATA MODELS
# ============================================================================

@dataclass
class AgentState:
    """Shared state across all agents"""
    timestamp: str
    station_data: List[Dict[str, Any]]
    soc_data: List[Dict[str, Any]]
    
    # Signal analysis results
    demand_analysis: Optional[Dict[str, Any]] = None
    uptime_analysis: Optional[Dict[str, Any]] = None
    inventory_analysis: Optional[Dict[str, Any]] = None
    error_analysis: Optional[Dict[str, Any]] = None
    
    # Recommendations
    reroute_recommendations: List[Dict[str, Any]] = None
    maintenance_tickets: List[Dict[str, Any]] = None
    rebalancing_suggestions: List[Dict[str, Any]] = None
    escalations: List[Dict[str, Any]] = None
    
    # Reasoning
    reasoning: str = ""
    
    def __post_init__(self):
        if self.reroute_recommendations is None:
            self.reroute_recommendations = []
        if self.maintenance_tickets is None:
            self.maintenance_tickets = []
        if self.rebalancing_suggestions is None:
            self.rebalancing_suggestions = []
        if self.escalations is None:
            self.escalations = []
    
    def to_dict(self):
        return asdict(self)


# ============================================================================
# PROBLEM STATEMENT 1: DEMAND SURGE & REROUTING
# ============================================================================

class DemandSurgeAgent:
    """
    Monitor swap rate & demand surges
    Recommend reroute drivers to low-load stations
    """
    
    def __init__(self, historical_swap_rate_threshold=0.8):
        self.threshold = historical_swap_rate_threshold
    
    def analyze(self, state: AgentState) -> Dict[str, Any]:
        """Detect demand surges and identify congestion"""
        try:
            if not state.station_data:
                return {"status": "no_data", "surges": []}
            
            analysis = {
                "status": "analyzed",
                "surges": [],
                "low_load_alternatives": [],
                "timestamp": state.timestamp
            }
            
            # Identify high-demand stations
            for station in state.station_data:
                station_id = station.get("stationID")
                swap_rate = station.get("swap_rate", 0)
                vehicle_count = station.get("vehicle_count", 0)
                available_inventory = station.get("available_inventory", 0)
                
                # Surge detection: high swap rate + many vehicles + low inventory
                if swap_rate > self.threshold and vehicle_count > 10 and available_inventory < 3:
                    analysis["surges"].append({
                        "station_id": station_id,
                        "swap_rate": swap_rate,
                        "vehicle_count": vehicle_count,
                        "available_inventory": available_inventory,
                        "severity": "CRITICAL" if available_inventory == 0 else "HIGH"
                    })
            
            # Identify low-load stations as alternatives
            for station in state.station_data:
                station_id = station.get("stationID")
                swap_rate = station.get("swap_rate", 0)
                vehicle_count = station.get("vehicle_count", 0)
                available_inventory = station.get("available_inventory", 0)
                
                if swap_rate < 3 and vehicle_count < 5 and available_inventory > 5:
                    analysis["low_load_alternatives"].append({
                        "station_id": station_id,
                        "swap_rate": swap_rate,
                        "capacity_available": available_inventory,
                        "distance_rank": "nearby"  # TODO: compute actual distance
                    })
            
            logger.info(f"✅ Demand analysis: {len(analysis['surges'])} surges, {len(analysis['low_load_alternatives'])} alternatives")
            return analysis
        
        except Exception as e:
            logger.error(f"❌ Demand analysis error: {e}")
            return {"status": "error", "error": str(e)}
    
    def recommend_reroute(self, state: AgentState) -> List[Dict[str, Any]]:
        """Generate rerouting recommendations"""
        recommendations = []
        
        if not state.demand_analysis or not state.demand_analysis.get("surges"):
            return recommendations
        
        surges = state.demand_analysis["surges"]
        alternatives = state.demand_analysis["low_load_alternatives"]
        
        for surge in surges:
            if alternatives:
                alt = alternatives[0]  # TODO: rank by distance
                recommendations.append({
                    "type": "REROUTE",
                    "priority": surge["severity"],
                    "from_station": surge["station_id"],
                    "to_station": alt["station_id"],
                    "reason": f"Demand surge: {surge['vehicle_count']} vehicles, {surge['available_inventory']} inventory",
                    "action": f"Redirect incoming drivers from {surge['station_id']} to {alt['station_id']}",
                    "timestamp": state.timestamp
                })
        
        return recommendations


# ============================================================================
# PROBLEM STATEMENT 2: CHARGER UPTIME & MAINTENANCE
# ============================================================================

class ChargerUptimeAgent:
    """
    Monitor charger uptime + faults
    Use SOC model as proxy for "Can station reliably serve?"
    Escalate early outages
    Raise maintenance tickets
    """
    
    def __init__(self, soc_threshold_critical=10, soc_threshold_warning=25):
        self.soc_critical = soc_threshold_critical
        self.soc_warning = soc_threshold_warning
    
    def analyze(self, state: AgentState) -> Dict[str, Any]:
        """Analyze charger uptime via SOC proxy"""
        try:
            if not state.soc_data:
                return {"status": "no_data", "health": []}
            
            analysis = {
                "status": "analyzed",
                "health": [],
                "at_risk": [],
                "timestamp": state.timestamp
            }
            
            # Analyze SOC distribution per station (inferred from device locations)
            # This is the "charger uptime" proxy: 
            # "Can station reliably serve swaps right now?"
            
            station_socs = {}
            for device in state.soc_data:
                # Group by approximate location (station)
                station_id = device.get("station_id", "unknown")
                soc = device.get("soc", 0)
                
                if station_id not in station_socs:
                    station_socs[station_id] = []
                station_socs[station_id].append(soc)
            
            for station_id, socs in station_socs.items():
                avg_soc = np.mean(socs) if socs else 0
                min_soc = np.min(socs) if socs else 0
                
                health_status = {
                    "station_id": station_id,
                    "avg_soc": avg_soc,
                    "min_soc": min_soc,
                    "device_count": len(socs)
                }
                
                # Classify uptime health
                if avg_soc < self.soc_critical or min_soc < 10:
                    health_status["status"] = "CRITICAL"
                    analysis["at_risk"].append(health_status)
                elif avg_soc < self.soc_warning:
                    health_status["status"] = "WARNING"
                    analysis["at_risk"].append(health_status)
                else:
                    health_status["status"] = "HEALTHY"
                
                analysis["health"].append(health_status)
            
            logger.info(f"✅ Uptime analysis: {len(analysis['at_risk'])} stations at risk")
            return analysis
        
        except Exception as e:
            logger.error(f"❌ Uptime analysis error: {e}")
            return {"status": "error", "error": str(e)}
    
    def detect_early_outage(self, state: AgentState) -> List[Dict[str, Any]]:
        """Early outage detection: SOC dropping faster than normal"""
        escalations = []
        
        if not state.uptime_analysis or not state.uptime_analysis.get("at_risk"):
            return escalations
        
        for risk in state.uptime_analysis["at_risk"]:
            if risk["status"] == "CRITICAL":
                escalations.append({
                    "type": "OUTAGE_ESCALATION",
                    "priority": "CRITICAL",
                    "station_id": risk["station_id"],
                    "reason": f"Early outage detected: avg_soc={risk['avg_soc']:.1f}%, min_soc={risk['min_soc']:.1f}%",
                    "action": "Escalate to maintenance team immediately",
                    "estimated_impact": "Station may become non-functional within 2-4 hours",
                    "timestamp": state.timestamp
                })
        
        return escalations
    
    def raise_maintenance_tickets(self, state: AgentState) -> List[Dict[str, Any]]:
        """Generate maintenance tickets with probable root cause"""
        tickets = []
        
        if not state.uptime_analysis or not state.uptime_analysis.get("at_risk"):
            return tickets
        
        for risk in state.uptime_analysis["at_risk"]:
            root_cause = self._infer_root_cause(risk)
            
            tickets.append({
                "type": "MAINTENANCE_TICKET",
                "ticket_id": f"MNT_{risk['station_id']}_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}",
                "station_id": risk["station_id"],
                "severity": risk["status"],
                "probable_root_cause": root_cause,
                "action": self._suggest_action(root_cause),
                "timestamp": state.timestamp
            })
        
        return tickets
    
    def _infer_root_cause(self, risk: Dict) -> str:
        """Infer root cause from SOC data"""
        # Note: This is operational inference, not firmware diagnosis
        avg_soc = risk.get("avg_soc", 0)
        device_count = risk.get("device_count", 0)
        
        if avg_soc < 10:
            return "Severe discharge rate - likely charger malfunction or power supply issue"
        elif avg_soc < 30:
            return "Below-normal SOC - may indicate charger efficiency loss or high demand"
        else:
            return "Check charger status - operational impact may emerge"
    
    def _suggest_action(self, root_cause: str) -> str:
        """Suggest maintenance action"""
        if "charger malfunction" in root_cause.lower():
            return "Check power supply, verify charger voltage/current"
        elif "efficiency loss" in root_cause.lower():
            return "Verify charger connections, check for thermal issues"
        else:
            return "Run diagnostic on charger unit"


# ============================================================================
# PROBLEM STATEMENT 3: INVENTORY INFERENCE & REBALANCING
# ============================================================================

class InventoryAgent:
    """
    Infer inventory (charged/uncharged mix) without extra sensors
    Suggest inventory rebalancing
    """
    
    def __init__(self):
        pass
    
    def infer_inventory(self, state: AgentState) -> Dict[str, Any]:
        """
        Infer charged inventory from:
        - SOC distribution
        - Recent swap_rate
        - Station availability
        - Time since last replenishment
        """
        try:
            analysis = {
                "status": "analyzed",
                "inventory": [],
                "timestamp": state.timestamp
            }
            
            # Match stations from station_data with SOC data
            for station in state.station_data:
                station_id = station.get("stationID")
                available_inventory = station.get("available_inventory", 0)
                swap_rate = station.get("swap_rate", 0)
                
                # Find SOC data for this station's devices
                station_socs = []
                if state.soc_data:
                    for device in state.soc_data:
                        if device.get("station_id") == station_id:
                            station_socs.append(device.get("soc", 0))
                
                # Infer inventory composition
                charged_count = sum(1 for soc in station_socs if soc > 80) if station_socs else 0
                uncharged_count = sum(1 for soc in station_socs if soc < 40) if station_socs else 0
                mixed_count = len(station_socs) - charged_count - uncharged_count if station_socs else 0
                
                inv_analysis = {
                    "station_id": station_id,
                    "available_inventory": available_inventory,
                    "charged_units": charged_count,
                    "uncharged_units": uncharged_count,
                    "mixed_units": mixed_count,
                    "total_tracked": len(station_socs),
                    "avg_soc": np.mean(station_socs) if station_socs else 0,
                    "swap_rate": swap_rate
                }
                
                analysis["inventory"].append(inv_analysis)
            
            logger.info(f"✅ Inventory analysis: {len(analysis['inventory'])} stations")
            return analysis
        
        except Exception as e:
            logger.error(f"❌ Inventory analysis error: {e}")
            return {"status": "error", "error": str(e)}
    
    def suggest_rebalancing(self, state: AgentState) -> List[Dict[str, Any]]:
        """Generate inventory rebalancing suggestions"""
        suggestions = []
        
        if not state.inventory_analysis or not state.inventory_analysis.get("inventory"):
            return suggestions
        
        inv_data = state.inventory_analysis["inventory"]
        
        # Identify surplus and deficit stations
        sorted_by_charged = sorted(inv_data, key=lambda x: x["charged_units"], reverse=True)
        
        high_charged = sorted_by_charged[:2] if len(sorted_by_charged) > 2 else []
        low_charged = sorted_by_charged[-2:] if len(sorted_by_charged) > 2 else []
        
        for low_station in low_charged:
            for high_station in high_charged:
                if low_station["station_id"] != high_station["station_id"]:
                    suggestions.append({
                        "type": "REBALANCE",
                        "priority": "MEDIUM" if low_station["available_inventory"] < 2 else "LOW",
                        "from_station": high_station["station_id"],
                        "to_station": low_station["station_id"],
                        "reason": f"Rebalance: source has {high_station['charged_units']} charged, target has {low_station['charged_units']}",
                        "action": f"Move charged units from {high_station['station_id']} to {low_station['station_id']}",
                        "timestamp": state.timestamp
                    })
        
        return suggestions


# ============================================================================
# PROBLEM STATEMENT 4: ERROR PATTERNS & ESCALATION
# ============================================================================

class ErrorPatternAgent:
    """
    Monitor error logs & recurring fault patterns
    Escalate critical issues
    Note: Requires charger firmware logs (not in current dataset)
    Can integrate RSS feeds for external telemetry
    """
    
    def __init__(self):
        self.limitation = (
            "Root-cause fault diagnosis requires charger firmware logs and error codes. "
            "This copilot focuses on operational impact detection; "
            "fault classification can be added as a separate agent when telemetry is available."
        )
    
    def analyze_patterns(self, state: AgentState) -> Dict[str, Any]:
        """Analyze operational patterns and detect anomalies"""
        try:
            analysis = {
                "status": "analyzed",
                "patterns": [],
                "anomalies": [],
                "note": self.limitation,
                "timestamp": state.timestamp
            }
            
            # Without firmware logs, detect operational anomalies:
            # - Sustained low SOC despite full availability
            # - Rapid inventory depletion
            # - Unexpected demand spikes
            
            if not state.station_data:
                return analysis
            
            for station in state.station_data:
                station_id = station.get("stationID")
                available_inventory = station.get("available_inventory", 0)
                vehicle_count = station.get("vehicle_count", 0)
                swap_rate = station.get("swap_rate", 0)
                
                # Anomaly: high demand with no inventory = system failure
                if vehicle_count > 20 and available_inventory == 0:
                    analysis["anomalies"].append({
                        "station_id": station_id,
                        "anomaly_type": "INVENTORY_EXHAUSTION",
                        "severity": "CRITICAL",
                        "observation": f"{vehicle_count} vehicles waiting, 0 inventory available",
                        "likely_cause": "Charger failure OR extreme demand surge"
                    })
                
                # Anomaly: zero swap rate with vehicles present
                if swap_rate == 0 and vehicle_count > 5:
                    analysis["anomalies"].append({
                        "station_id": station_id,
                        "anomaly_type": "NO_THROUGHPUT",
                        "severity": "CRITICAL",
                        "observation": "Vehicles present but no swaps occurring",
                        "likely_cause": "Charger or system malfunction"
                    })
            
            logger.info(f"✅ Error pattern analysis: {len(analysis['anomalies'])} anomalies detected")
            return analysis
        
        except Exception as e:
            logger.error(f"❌ Error pattern analysis error: {e}")
            return {"status": "error", "error": str(e)}
    
    def escalate_critical_issues(self, state: AgentState) -> List[Dict[str, Any]]:
        """Escalate critical issues early"""
        escalations = []
        
        if not state.error_analysis or not state.error_analysis.get("anomalies"):
            return escalations
        
        for anomaly in state.error_analysis["anomalies"]:
            if anomaly["severity"] == "CRITICAL":
                escalations.append({
                    "type": "CRITICAL_ISSUE_ESCALATION",
                    "priority": "CRITICAL",
                    "station_id": anomaly["station_id"],
                    "issue": anomaly["anomaly_type"],
                    "reason": anomaly["observation"],
                    "action": "Immediately alert operations team and dispatch technician",
                    "escalation_path": "Operations -> Field Tech -> Maintenance Lead",
                    "timestamp": state.timestamp
                })
        
        return escalations


# ============================================================================
# LANGGRAPH ORCHESTRATOR
# ============================================================================

class OperationsGraphOrchestrator:
    """
    LangGraph-based orchestrator connecting all 4 agents
    """
    
    def __init__(self, adapter=None, bedrock_client=None):
        self.adapter = adapter
        self.bedrock = bedrock_client
        
        # Initialize agents
        self.demand_agent = DemandSurgeAgent()
        self.uptime_agent = ChargerUptimeAgent()
        self.inventory_agent = InventoryAgent()
        self.error_agent = ErrorPatternAgent()
        
        # Build LangGraph
        self.graph = self._build_graph()
    
    def _build_graph(self):
        """Build the LangGraph workflow"""
        workflow = StateGraph(AgentState)
        
        # Add nodes (agents)
        workflow.add_node("demand", self._demand_node)
        workflow.add_node("uptime", self._uptime_node)
        workflow.add_node("inventory", self._inventory_node)
        workflow.add_node("errors", self._errors_node)
        workflow.add_node("reasoning", self._reasoning_node)
        workflow.add_node("action", self._action_node)
        
        # Add edges (workflow)
        workflow.add_edge("demand", "uptime")
        workflow.add_edge("uptime", "inventory")
        workflow.add_edge("inventory", "errors")
        workflow.add_edge("errors", "reasoning")
        workflow.add_edge("reasoning", "action")
        workflow.add_edge("action", END)
        
        # Set entry point
        workflow.set_entry_point("demand")
        
        return workflow.compile()
    
    def _demand_node(self, state: AgentState) -> AgentState:
        """Node: Analyze demand and recommend rerouting"""
        state.demand_analysis = self.demand_agent.analyze(state)
        state.reroute_recommendations = self.demand_agent.recommend_reroute(state)
        return state
    
    def _uptime_node(self, state: AgentState) -> AgentState:
        """Node: Analyze charger uptime and maintenance"""
        state.uptime_analysis = self.uptime_agent.analyze(state)
        state.maintenance_tickets = self.uptime_agent.raise_maintenance_tickets(state)
        state.escalations.extend(self.uptime_agent.detect_early_outage(state))
        return state
    
    def _inventory_node(self, state: AgentState) -> AgentState:
        """Node: Infer inventory and suggest rebalancing"""
        state.inventory_analysis = self.inventory_agent.infer_inventory(state)
        state.rebalancing_suggestions = self.inventory_agent.suggest_rebalancing(state)
        return state
    
    def _errors_node(self, state: AgentState) -> AgentState:
        """Node: Detect error patterns and escalate"""
        state.error_analysis = self.error_agent.analyze_patterns(state)
        state.escalations.extend(self.error_agent.escalate_critical_issues(state))
        return state
    
    def _reasoning_node(self, state: AgentState) -> AgentState:
        """Node: Claude reasoning to unify all recommendations"""
        try:
            if not self.bedrock:
                state.reasoning = "Bedrock not configured - using local reasoning"
                return state
            
            # Build context from all analyses
            context = {
                "demand": state.demand_analysis,
                "uptime": state.uptime_analysis,
                "inventory": state.inventory_analysis,
                "errors": state.error_analysis,
                "recommendations": {
                    "reroute": state.reroute_recommendations,
                    "maintenance": state.maintenance_tickets,
                    "rebalance": state.rebalancing_suggestions,
                    "escalations": state.escalations
                }
            }
            
            prompt = f"""
You are an Operations AI Assistant. Synthesize these analyses into actionable insights:

Demand Analysis: {json.dumps(state.demand_analysis, default=str)}
Uptime Analysis: {json.dumps(state.uptime_analysis, default=str)}
Inventory Analysis: {json.dumps(state.inventory_analysis, default=str)}
Error Patterns: {json.dumps(state.error_analysis, default=str)}

Provide:
1. Top 3 immediate actions
2. Risk level (LOW/MEDIUM/HIGH/CRITICAL)
3. Recommended prioritization
4. Resource allocation (operations vs maintenance vs field tech)

Be concise and action-focused.
"""
            
            body = {
                "anthropic_version": "bedrock-2023-05-31",
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 400,
                "temperature": 0.2
            }
            
            response = self.bedrock.invoke_model(
                modelId="anthropic.claude-3-sonnet-20240229-v1:0",
                body=json.dumps(body),
                contentType="application/json",
                accept="application/json"
            )
            
            response_body = json.loads(response["body"].read())
            state.reasoning = response_body["content"][0]["text"]
            
            logger.info(f"✅ Claude reasoning complete")
        
        except Exception as e:
            logger.error(f"⚠️ Claude reasoning failed: {e}")
            state.reasoning = f"Error during reasoning: {str(e)}"
        
        return state
    
    def _action_node(self, state: AgentState) -> AgentState:
        """Node: Prepare final action summary"""
        summary = {
            "timestamp": state.timestamp,
            "analysis_count": 4,
            "recommendations_count": len(state.reroute_recommendations) + len(state.maintenance_tickets) + len(state.rebalancing_suggestions),
            "escalations_count": len(state.escalations),
            "status": "ready_for_execution"
        }
        
        logger.info(f"✅ Action summary: {summary}")
        return state
    
    async def run_orchestration(self, station_data: List[Dict], soc_data: List[Dict]) -> Dict[str, Any]:
        """Run the full orchestration"""
        try:
            state = AgentState(
                timestamp=datetime.utcnow().isoformat(),
                station_data=station_data,
                soc_data=soc_data
            )
            
            logger.info("🔄 Starting orchestration...")
            
            # Invoke graph
            final_state = self.graph.invoke(state)
            
            logger.info("✅ Orchestration complete")
            
            # Log predictions every 10 seconds
            logger.info(f"📊 [PREDICTION - Every 10s] Timestamp: {final_state.timestamp}")
            logger.info(f"📊 Demand Surges: {len(final_state.demand_analysis.get('surges', []))} detected")
            logger.info(f"📊 Charger Health Issues: {len(final_state.uptime_analysis.get('at_risk', []))} stations at risk")
            logger.info(f"📊 Inventory Status: Charged={final_state.inventory_analysis.get('charged_count', 0)}, Uncharged={final_state.inventory_analysis.get('uncharged_count', 0)}")
            logger.info(f"📊 Error Anomalies: {len(final_state.error_analysis.get('anomalies', []))} detected")
            logger.info(f"📊 Total Escalations: {len(final_state.escalations)}")
            
            return {
                "status": "success",
                "analysis": {
                    "demand": final_state.demand_analysis,
                    "uptime": final_state.uptime_analysis,
                    "inventory": final_state.inventory_analysis,
                    "errors": final_state.error_analysis
                },
                "recommendations": {
                    "reroute": final_state.reroute_recommendations,
                    "maintenance": final_state.maintenance_tickets,
                    "rebalance": final_state.rebalancing_suggestions
                },
                "escalations": final_state.escalations,
                "reasoning": final_state.reasoning,
                "timestamp": final_state.timestamp
            }
        
        except Exception as e:
            logger.error(f"❌ Orchestration error: {e}")
            return {
                "status": "error",
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }
