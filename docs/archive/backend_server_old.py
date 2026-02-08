#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Production Backend Server for Operations Copilot
REST API + Scheduled Predictions + Alert Routing
"""

import json
import logging
import os
import csv
import math
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, BackgroundTasks, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn
from typing import Set
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
import boto3
from botocore.exceptions import ClientError, NoCredentialsError

from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Import our modules
from ops_copilot.db.supabase_adapter import get_supabase_adapter
from ops_copilot.agents.lstm_agents import SimpleCongestionAgent, SimpleUptimeAgent
from ops_copilot.agents.langgraph_orchestrator import OperationsGraphOrchestrator

# ============================================================================
# PYDANTIC MODELS
# ============================================================================

class StationDataInput(BaseModel):
    """Input schema for station data"""
    timestamp: str
    stationID: str
    avg_soc: float
    location: str
    swap_rate: float
    vehicle_count: int
    available_inventory: int
    congestion: str


class SOCDataInput(BaseModel):
    """Input schema for SOC data"""
    date: str
    deviceId: str
    ts: str
    lat: float
    lon: float
    soc: float
    discharging_time: str
    charge_start_time: str


class PredictionResponse(BaseModel):
    """Response schema for predictions"""
    station_id: str
    predicted_congestion: str
    risk_level: str
    vehicle_count: int
    available_inventory: int
    timestamp: str
    confidence: float = 0.95


class AlertNotification(BaseModel):
    """Alert notification schema"""
    alert_id: str
    station_id: str
    risk_level: str
    message: str
    nearby_drivers: List[str]
    created_at: str
    recommended_action: str


# ============================================================================
# BACKEND SERVICE CLASS
# ============================================================================

class OperationsCopilotBackend:
    """Main backend service orchestrator"""
    
    def __init__(self):
        """Initialize backend components"""
        self.adapter = get_supabase_adapter()
        self.congestion_agent = SimpleCongestionAgent()
        self.uptime_agent = SimpleUptimeAgent()
        # LangGraph orchestrator for multi-agent analysis (RAG + orchestration)
        try:
            self.orchestrator = OperationsGraphOrchestrator(adapter=self.adapter, bedrock_client=self.bedrock)
            logger.info("✅ LangGraph orchestrator initialized")
        except Exception as e:
            logger.warning(f"⚠️ LangGraph orchestrator init failed: {e}")
            self.orchestrator = None
        self.scheduler = BackgroundScheduler()
        self.alerts: List[Dict[str, Any]] = []
        
        # Initialize Bedrock for Claude
        self.aws_region = os.getenv("AWS_REGION", "us-west-2")
        self.bedrock_model = os.getenv(
            "BEDROCK_MODEL_ID",
            "anthropic.claude-3-sonnet-20240229-v1:0"
        )
        
        try:
            self.bedrock = boto3.client(
                service_name="bedrock-runtime",
                region_name=self.aws_region
            )
            logger.info(f"✅ Bedrock client initialized (region: {self.aws_region})")
        except Exception as e:
            logger.warning(f"⚠️ Bedrock initialization: {e}")
            self.bedrock = None
    
    def start_scheduler(self):
        """Start background scheduler for predictions"""
        try:
            # Add job: Run predictions every 10 minutes
            self.scheduler.add_job(
                self.run_predictions,
                trigger=IntervalTrigger(minutes=10),
                id='prediction_job',
                name='Run congestion and uptime predictions every 10 minutes',
                replace_existing=True
            )
            
            self.scheduler.start()
            logger.info("✅ Scheduler started - predictions every 10 minutes")
        except Exception as e:
            logger.error(f"❌ Scheduler error: {e}")
    
    def stop_scheduler(self):
        """Stop background scheduler"""
        try:
            self.scheduler.shutdown()
            logger.info("✅ Scheduler stopped")
        except Exception as e:
            logger.error(f"❌ Error stopping scheduler: {e}")
    
    def run_predictions(self):
        """Run congestion and uptime predictions"""
        try:
            logger.info("[SCHEDULED] Running predictions...")
            
            # Run congestion analysis
            congestion_results = self.congestion_agent.run()
            logger.info(f"✅ Congestion analysis complete: {len(congestion_results)} stations")
            
            # Run uptime analysis
            uptime_results = self.uptime_agent.run()
            logger.info(f"✅ Uptime analysis complete: {len(uptime_results)} devices")
            
            # Generate and send alerts
            self.generate_alerts(congestion_results, uptime_results)
            
        except Exception as e:
            logger.error(f"❌ Prediction error: {e}")
    
    def generate_alerts(self, congestion_results: List[Dict], uptime_results: List[Dict]):
        """Generate and dispatch alerts"""
        try:
            # Filter CRITICAL and HIGH alerts
            critical_stations = [r for r in congestion_results if r['risk_level'] in ['CRITICAL', 'HIGH']]
            critical_devices = [r for r in uptime_results if r['risk_level'] in ['CRITICAL', 'HIGH']]
            
            # Create station alerts
            for station in critical_stations:
                alert = {
                    'alert_id': f"CONG_{station['station_id']}_{datetime.utcnow().isoformat()}",
                    'station_id': station['station_id'],
                    'type': 'CONGESTION',
                    'risk_level': station['risk_level'],
                    'predicted_congestion': station['predicted_congestion'],
                    'message': f"{station['risk_level']} congestion predicted at {station['station_id']}",
                    'created_at': datetime.utcnow().isoformat(),
                    'nearby_drivers': self.find_nearby_drivers(station['station_id']),
                    'recommended_action': self.get_congestion_action(station['risk_level'])
                }
                self.alerts.append(alert)
                self.dispatch_alert(alert)
            
            # Create uptime alerts
            for device in critical_devices:
                alert = {
                    'alert_id': f"UPTIME_{device['device_id']}_{datetime.utcnow().isoformat()}",
                    'device_id': device['device_id'],
                    'type': 'UPTIME',
                    'risk_level': device['risk_level'],
                    'current_soc': device['current_soc'],
                    'message': f"{device['risk_level']} battery issue at {device['device_id']}: {device['current_soc']:.1f}%",
                    'created_at': datetime.utcnow().isoformat(),
                    'recommended_action': self.get_uptime_action(device['risk_level'], device['current_soc'])
                }
                self.alerts.append(alert)
                logger.info(f"🚨 {alert['message']}")
            
            logger.info(f"📢 Generated {len(critical_stations) + len(critical_devices)} alerts")
            
        except Exception as e:
            logger.error(f"❌ Alert generation error: {e}")
    
    def dispatch_alert(self, alert: Dict):
        """Dispatch alert to drivers via Slack, Email, or WebSocket"""
        try:
            # TODO: Implement actual alert dispatch
            # Options:
            # 1. Slack webhook
            # 2. Email SES
            # 3. WebSocket to mobile app
            # 4. Push notifications
            
            logger.info(f"📤 Dispatching alert to {len(alert.get('nearby_drivers', []))} drivers")
            
            # Placeholder: Log alert
            alert_json = json.dumps(alert, indent=2)
            logger.info(f"Alert payload:\n{alert_json}")
            
        except Exception as e:
            logger.error(f"❌ Alert dispatch error: {e}")
    
    def find_nearby_drivers(self, station_id: str, radius_km: float = 5.0) -> List[str]:
        """Find drivers near congested station"""
        # TODO: Implement geolocation logic
        # Query: SELECT driver_id FROM active_drivers WHERE distance(lat, lon, station_lat, station_lon) <= radius_km
        return []
    
    def get_congestion_action(self, risk_level: str) -> str:
        """Get recommended action for congestion"""
        actions = {
            'CRITICAL': 'Immediately reroute drivers to nearby stations',
            'HIGH': 'Suggest rerouting to reduce load',
            'MEDIUM': 'Monitor closely',
            'LOW': 'No action needed'
        }
        return actions.get(risk_level, 'Monitor')
    
    def get_uptime_action(self, risk_level: str, soc: float) -> str:
        """Get recommended action for uptime issues"""
        if soc < 20:
            return 'CRITICAL: Charger offline - immediate maintenance required'
        elif soc < 40:
            return 'HIGH: Charger degraded - schedule maintenance within 2 hours'
        return 'Monitor'
    
    def call_claude(self, prompt: str, max_tokens: int = 500) -> str:
        """Call Claude via Bedrock"""
        if not self.bedrock:
            return "Bedrock not configured"
        
        try:
            body = {
                "anthropic_version": "bedrock-2023-05-31",
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": max_tokens,
                "temperature": 0.2
            }
            
            response = self.bedrock.invoke_model(
                modelId=self.bedrock_model,
                body=json.dumps(body),
                contentType="application/json",
                accept="application/json"
            )
            
            response_body = json.loads(response["body"].read())
            return response_body["content"][0]["text"]
        
        except Exception as e:
            logger.error(f"❌ Claude call failed: {e}")
            return f"Error: {str(e)}"


# ============================================================================
# FASTAPI APP
# ============================================================================

backend = OperationsCopilotBackend()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup/shutdown"""
    # Startup
    logger.info("🚀 Starting Operations Copilot Backend")
    backend.start_scheduler()
    yield
    # Shutdown
    logger.info("🛑 Shutting down Operations Copilot Backend")
    backend.stop_scheduler()


app = FastAPI(
    title="Operations Copilot Backend",
    description="AI-powered battery swap station operations management",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Active WebSocket connections
active_connections: Set[WebSocket] = set()


# ============================================================================
# WEBSOCKET HANDLERS (CHATBOT)
# ============================================================================

@app.websocket("/ws/chat")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for real-time chatbot communication"""
    await websocket.accept()
    active_connections.add(websocket)
    
    try:
        logger.info("✅ New chatbot connection established")
        
        # Send welcome message
        await websocket.send_json({
            "type": "system",
            "message": "Welcome to Operations Copilot AI Assistant! Ask me anything about station congestion, battery uptime, or predictions.",
            "timestamp": datetime.utcnow().isoformat()
        })
        
        while True:
            # Receive message from client
            data = await websocket.receive_json()
            
            if data["type"] == "message":
                user_message = data.get("message", "").strip()
                logger.info(f"💬 User: {user_message}")
                
                # Send typing indicator
                await websocket.send_json({
                    "type": "typing",
                    "timestamp": datetime.utcnow().isoformat()
                })
                
                # Get context if requested
                context = {}
                # If user requests a full analysis/orchestration, run LangGraph orchestrator and include result
                if any(word in user_message.lower() for word in ["orchestrate", "run orchestration", "full analysis", "analyze system"]):
                    await websocket.send_json({
                        "type": "system",
                        "message": "🔄 Running full orchestration analysis... this may take a few seconds",
                        "timestamp": datetime.utcnow().isoformat()
                    })
                    try:
                        station_data = []
                        soc_data = []
                        # Attempt to fetch recent data from adapter if available
                        if hasattr(backend, 'adapter') and backend.adapter:
                            try:
                                if hasattr(backend.adapter, 'fetch_recent_station_data'):
                                    # adapter method may be async
                                    maybe = backend.adapter.fetch_recent_station_data()
                                    station_data = await maybe if hasattr(maybe, '__await__') else maybe
                                elif hasattr(backend.adapter, 'get_recent_stations'):
                                    station_data = backend.adapter.get_recent_stations()
                            except Exception:
                                station_data = []

                            try:
                                if hasattr(backend.adapter, 'fetch_recent_soc_data'):
                                    maybe2 = backend.adapter.fetch_recent_soc_data()
                                    soc_data = await maybe2 if hasattr(maybe2, '__await__') else maybe2
                                elif hasattr(backend.adapter, 'get_recent_soc'):
                                    soc_data = backend.adapter.get_recent_soc()
                            except Exception:
                                soc_data = []

                        if backend.orchestrator:
                            orchestration_result = await backend.orchestrator.run_orchestration(station_data, soc_data)
                        else:
                            orchestration_result = {"status": "orchestrator_unavailable"}

                        await websocket.send_json({
                            "type": "orchestration",
                            "result": orchestration_result,
                            "timestamp": datetime.utcnow().isoformat()
                        })
                    except Exception as e:
                        logger.error(f"❌ Orchestration error: {e}")
                        await websocket.send_json({
                            "type": "system",
                            "message": f"Orchestration failed: {e}",
                            "timestamp": datetime.utcnow().isoformat()
                        })
                if any(word in user_message.lower() for word in ["predict", "prediction", "congestion"]):
                    context["predictions"] = backend.congestion_agent.run()[:3]
                if any(word in user_message.lower() for word in ["battery", "uptime", "soc", "charge"]):
                    context["uptime"] = backend.uptime_agent.run()[:3]
                if any(word in user_message.lower() for word in ["alert", "critical", "warning"]):
                    context["alerts"] = backend.alerts[-5:]
                
                # Build prompt for Claude
                prompt = f"User question: {user_message}\n"
                if context:
                    prompt += f"Context data: {json.dumps(context, default=str)}\n"
                prompt += "Provide a concise, actionable response for battery swap station operations."
                
                # Get response from Claude
                ai_response = backend.call_claude(prompt, max_tokens=300)
                
                # Send response
                await websocket.send_json({
                    "type": "message",
                    "sender": "assistant",
                    "message": ai_response,
                    "timestamp": datetime.utcnow().isoformat(),
                    "context_used": list(context.keys()) if context else []
                })
                
            elif data["type"] == "command":
                # Handle special commands
                command = data.get("command", "").lower()
                
                if command == "get_predictions":
                    predictions = backend.congestion_agent.run()
                    await websocket.send_json({
                        "type": "data",
                        "data_type": "predictions",
                        "count": len(predictions),
                        "preview": predictions[:3],
                        "timestamp": datetime.utcnow().isoformat()
                    })
                
                elif command == "get_uptime":
                    uptime = backend.uptime_agent.run()
                    await websocket.send_json({
                        "type": "data",
                        "data_type": "uptime",
                        "count": len(uptime),
                        "preview": uptime[:3],
                        "timestamp": datetime.utcnow().isoformat()
                    })
                
                elif command == "get_alerts":
                    alerts = backend.alerts[-10:]
                    await websocket.send_json({
                        "type": "data",
                        "data_type": "alerts",
                        "count": len(alerts),
                        "alerts": alerts,
                        "timestamp": datetime.utcnow().isoformat()
                    })
                
                elif command == "trigger_predictions":
                    backend.run_predictions()
                    await websocket.send_json({
                        "type": "system",
                        "message": "✅ Predictions triggered successfully",
                        "timestamp": datetime.utcnow().isoformat()
                    })
    
    except WebSocketDisconnect:
        active_connections.discard(websocket)
        logger.info("❌ Chatbot connection closed")
    except Exception as e:
        logger.error(f"❌ WebSocket error: {e}")
        active_connections.discard(websocket)


async def broadcast_alert(alert: Dict[str, Any]):
    """Broadcast alert to all connected chatbot clients"""
    disconnected = set()
    for connection in active_connections:
        try:
            await connection.send_json({
                "type": "alert",
                "data": alert,
                "timestamp": datetime.utcnow().isoformat()
            })
        except Exception as e:
            logger.error(f"⚠️ Failed to send alert: {e}")
            disconnected.add(connection)
    
    # Clean up disconnected clients
    for connection in disconnected:
        active_connections.discard(connection)


# ============================================================================
# API ENDPOINTS
# ============================================================================

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "service": "Operations Copilot Backend",
        "scheduler": "running" if backend.scheduler.running else "stopped"
    }


@app.post("/api/v1/station-data")
async def ingest_station_data(data: StationDataInput):
    """Ingest station data from frontend"""
    try:
        logger.info(f"📥 Received station data: {data.stationID}")
        
        # TODO: Write to Supabase
        # adapter.insert_station_data(data.dict())
        
        return {
            "status": "success",
            "message": f"Station data for {data.stationID} ingested",
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"❌ Ingest error: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/v1/soc-data")
async def ingest_soc_data(data: SOCDataInput):
    """Ingest SOC data from IoT devices"""
    try:
        logger.info(f"📥 Received SOC data: {data.deviceId}")
        
        # TODO: Write to Supabase
        # adapter.insert_soc_data(data.dict())
        
        return {
            "status": "success",
            "message": f"SOC data for {data.deviceId} ingested",
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"❌ Ingest error: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/v1/predictions")
async def get_predictions(station_id: str = None, limit: int = 10):
    """Get latest predictions"""
    try:
        if station_id:
            # Get specific station prediction
            results = backend.congestion_agent.run(limit=1)
            filtered = [r for r in results if r['station_id'] == station_id]
            return {
                "status": "success",
                "predictions": filtered,
                "timestamp": datetime.utcnow().isoformat()
            }
        else:
            # Get recent predictions
            results = backend.congestion_agent.run(limit=limit)
            return {
                "status": "success",
                "count": len(results),
                "predictions": results,
                "timestamp": datetime.utcnow().isoformat()
            }
    except Exception as e:
        logger.error(f"❌ Prediction error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/uptime")
async def get_uptime_status(device_id: str = None, limit: int = 10):
    """Get latest uptime predictions"""
    try:
        if device_id:
            # Get specific device
            results = backend.uptime_agent.run(limit=1)
            filtered = [r for r in results if r['device_id'] == device_id]
            return {
                "status": "success",
                "results": filtered,
                "timestamp": datetime.utcnow().isoformat()
            }
        else:
            # Get recent uptime results
            results = backend.uptime_agent.run(limit=limit)
            return {
                "status": "success",
                "count": len(results),
                "results": results,
                "timestamp": datetime.utcnow().isoformat()
            }
    except Exception as e:
        logger.error(f"❌ Uptime error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/alerts")
async def get_alerts(risk_level: str = None):
    """Get active alerts"""
    try:
        if risk_level:
            filtered = [a for a in backend.alerts if a.get('risk_level') == risk_level]
            return {
                "status": "success",
                "count": len(filtered),
                "alerts": filtered,
                "timestamp": datetime.utcnow().isoformat()
            }
        else:
            return {
                "status": "success",
                "count": len(backend.alerts),
                "alerts": backend.alerts[-50:],  # Last 50 alerts
                "timestamp": datetime.utcnow().isoformat()
            }
    except Exception as e:
        logger.error(f"❌ Alerts error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/predictions/trigger")
async def trigger_predictions(background_tasks: BackgroundTasks):
    """Manually trigger predictions"""
    try:
        background_tasks.add_task(backend.run_predictions)
        return {
            "status": "success",
            "message": "Predictions triggered in background",
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"❌ Trigger error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/explanation/congestion")
async def explain_congestion(station_id: str):
    """Get Claude explanation for congestion"""
    try:
        prompt = f"""
Analyze congestion at station {station_id}.

Provide:
1. Why this congestion is happening
2. Immediate recommended actions
3. Expected resolution time
4. Impact on nearby drivers

Keep response under 200 words.
"""
        
        explanation = backend.call_claude(prompt, max_tokens=300)
        return {
            "status": "success",
            "station_id": station_id,
            "explanation": explanation,
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"❌ Explanation error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/recommendation/reroute")
async def get_reroute_recommendation(station_id: str):
    """Get Claude recommendation for rerouting"""
    try:
        prompt = f"""
Station {station_id} is experiencing congestion.

Recommend:
1. Top 3 nearest alternative stations
2. Estimated wait time difference
3. Driver incentives to encourage rerouting

Keep response under 150 words.
"""
        
        recommendation = backend.call_claude(prompt, max_tokens=250)
        return {
            "status": "success",
            "station_id": station_id,
            "recommendation": recommendation,
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"❌ Recommendation error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# NEW API ENDPOINTS FOR COPILOT DASHBOARD
# ============================================================================

@app.get("/api/v1/stations/nearby")
async def get_nearby_stations(latitude: float, longitude: float, radius_km: float = 5.0, limit: int = 10):
    """Get stations near user coordinates with real data"""
    try:
        import csv
        import math
        
        logger.info(f"🔍 Finding stations near ({latitude}, {longitude}) within {radius_km}km")
        
        # Load station distances CSV
        csv_path = os.path.join(os.path.dirname(__file__), '..', 'Ai_Copilot', 'station_distances_with_coords.csv')
        
        if not os.path.exists(csv_path):
            logger.warning(f"CSV not found at {csv_path}, using mock data")
            return {
                "status": "success",
                "nearby_stations": [],
                "user_location": {"latitude": latitude, "longitude": longitude},
                "timestamp": datetime.utcnow().isoformat()
            }
        
        def haversine_distance(lat1, lon1, lat2, lon2):
            """Calculate distance between two coordinates in km"""
            R = 6371  # Earth radius in km
            dlat = math.radians(lat2 - lat1)
            dlon = math.radians(lon2 - lon1)
            a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon/2)**2
            c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
            return R * c
        
        stations_data = []
        try:
            with open(csv_path, 'r') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    try:
                        station_id = row.get('stationId', row.get('station_id', ''))
                        lat = float(row.get('latitude', row.get('lat', 0)))
                        lon = float(row.get('longitude', row.get('lon', 0)))
                        
                        distance = haversine_distance(latitude, longitude, lat, lon)
                        
                        if distance <= radius_km:
                            stations_data.append({
                                'station_id': station_id,
                                'latitude': lat,
                                'longitude': lon,
                                'distance_km': round(distance, 2),
                                'name': f'Station {station_id}',
                                'location': f'{lat:.4f}, {lon:.4f}'
                            })
                    except (ValueError, KeyError):
                        continue
        except Exception as e:
            logger.error(f"❌ CSV parsing error: {e}")
            return {
                "status": "error",
                "message": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }
        
        # Sort by distance and limit
        stations_data.sort(key=lambda x: x['distance_km'])
        nearby_stations = stations_data[:limit]
        
        logger.info(f"✅ Found {len(nearby_stations)} stations within {radius_km}km")
        
        return {
            "status": "success",
            "user_location": {"latitude": latitude, "longitude": longitude},
            "radius_km": radius_km,
            "count": len(nearby_stations),
            "nearby_stations": nearby_stations,
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"❌ Nearby stations error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/stations/predict-congestion")
async def predict_station_congestion(station_id: str, historical_data: Optional[Dict] = None):
    """Predict congestion level for a specific station using the trained model"""
    try:
        logger.info(f"🔮 Predicting congestion for station {station_id}")
        
        # Run congestion prediction
        predictions = backend.congestion_agent.run(limit=5)
        
        # Find prediction for this station
        station_prediction = None
        for pred in predictions:
            if pred.get('station_id') == station_id:
                station_prediction = pred
                break
        
        if not station_prediction:
            # If not found in predictions, return empty prediction
            station_prediction = {
                'station_id': station_id,
                'predicted_congestion': 'LOW',
                'risk_level': 'LOW',
                'confidence': 0.0,
                'vehicle_count': 0
            }
        
        # Get rerouting suggestions if congestion is HIGH or CRITICAL
        reroute_suggestions = []
        if station_prediction.get('risk_level') in ['HIGH', 'CRITICAL']:
            logger.info(f"⚠️ High congestion detected at {station_id}, generating reroute suggestions")
            # Get nearby stations from CSV
            csv_path = os.path.join(os.path.dirname(__file__), '..', 'Ai_Copilot', 'station_distances.csv')
            try:
                with open(csv_path, 'r') as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        if row.get('origin_station') == station_id:
                            reroute_suggestions.append({
                                'station_id': row.get('neighbor_station'),
                                'distance_km': float(row.get('distance_km', 0))
                            })
                
                # Sort by distance and limit to top 5
                reroute_suggestions.sort(key=lambda x: x['distance_km'])
                reroute_suggestions = reroute_suggestions[:5]
            except Exception as e:
                logger.warning(f"Could not load reroute suggestions: {e}")
        
        return {
            "status": "success",
            "station_id": station_id,
            "prediction": station_prediction,
            "reroute_suggestions": reroute_suggestions,
            "alert": station_prediction.get('risk_level') in ['HIGH', 'CRITICAL'],
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"❌ Congestion prediction error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/stations/all")
async def get_all_stations():
    """Get all stations data from CSV"""
    try:
        import csv
        
        logger.info("📍 Loading all stations from CSV")
        
        csv_path = os.path.join(os.path.dirname(__file__), '..', 'Ai_Copilot', 'station_distances_with_coords.csv')
        
        if not os.path.exists(csv_path):
            logger.error(f"CSV not found at {csv_path}")
            raise HTTPException(status_code=404, detail="Stations data not found")
        
        stations_map = {}
        try:
            with open(csv_path, 'r') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    try:
                        station_id = row.get('stationId', row.get('station_id', ''))
                        if station_id and station_id not in stations_map:
                            lat = float(row.get('latitude', row.get('lat', 0)))
                            lon = float(row.get('longitude', row.get('lon', 0)))
                            
                            stations_map[station_id] = {
                                'station_id': station_id,
                                'latitude': lat,
                                'longitude': lon,
                                'name': f'Station {station_id}',
                                'location': f'{lat:.4f}, {lon:.4f}'
                            }
                    except (ValueError, KeyError):
                        continue
        except Exception as e:
            logger.error(f"❌ CSV parsing error: {e}")
            raise HTTPException(status_code=500, detail=str(e))
        
        stations = list(stations_map.values())
        logger.info(f"✅ Loaded {len(stations)} unique stations")
        
        return {
            "status": "success",
            "count": len(stations),
            "stations": stations,
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except HTTPException as e:
        raise e
    except Exception as e:
        logger.error(f"❌ Get stations error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/exchange-rate")
async def get_swap_rate(station_id: str):
    """Get swap rate for a specific station"""
    try:
        # This would come from a database in production
        # For now, generate based on congestion level
        predictions = backend.congestion_agent.run(limit=1)
        
        swap_rate = "₹50/swap"  # Base rate
        
        return {
            "status": "success",
            "station_id": station_id,
            "swap_rate": swap_rate,
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"❌ Swap rate error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# MAIN
# ============================================================================

if __name__ == "__main__":
    import csv
    
    port = int(os.getenv("PORT", 8000))
    
    logger.info(f"🚀 Starting Operations Copilot Backend on port {port}")
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=port,
        log_level="info"
    )
