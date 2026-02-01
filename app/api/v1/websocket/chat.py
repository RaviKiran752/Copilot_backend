"""
WebSocket chat handler.
"""
import logging
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends
from datetime import datetime

from app.services.chat_service import ChatService
from app.services.alert_service import AlertService
from app.services.prediction_service import PredictionService
from app.dependencies import get_chat_service, get_alert_service, get_prediction_service

router = APIRouter(tags=["WebSocket"])
logger = logging.getLogger(__name__)


@router.websocket("/ws/chat")
async def websocket_chat(
    websocket: WebSocket,
    chat_service: ChatService = Depends(get_chat_service),
    alert_service: AlertService = Depends(get_alert_service),
    prediction_service: PredictionService = Depends(get_prediction_service)
):
    """
    WebSocket endpoint for real-time chat with AI assistant.
    
    Message Types:
        - message: User message for AI processing
        - command: Special commands (get_predictions, get_uptime, get_alerts, trigger_predictions)
    """
    await websocket.accept()
    alert_service.register_websocket(websocket)
    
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
            
            if data.get("type") == "message":
                user_message = data.get("message", "").strip()
                logger.info(f"💬 User: {user_message}")
                
                # Send typing indicator
                await websocket.send_json({
                    "type": "typing",
                    "timestamp": datetime.utcnow().isoformat()
                })
                
                # Get context based on message keywords
                context = {}
                message_lower = user_message.lower()
                
                if any(word in message_lower for word in ["predict", "prediction", "congestion"]):
                    predictions = await prediction_service.get_congestion_predictions(limit=3)
                    context["predictions"] = predictions
                
                if any(word in message_lower for word in ["battery", "uptime", "soc", "charge"]):
                    uptime = await prediction_service.get_uptime_predictions(limit=3)
                    context["uptime"] = uptime
                
                if any(word in message_lower for word in ["alert", "critical", "warning"]):
                    alerts = alert_service.get_alerts(limit=5)
                    context["alerts"] = alerts
                
                # Get AI response
                ai_response = await chat_service.process_message(user_message, context)
                
                # Send response
                await websocket.send_json({
                    "type": "message",
                    "sender": "assistant",
                    "message": ai_response,
                    "timestamp": datetime.utcnow().isoformat(),
                    "context_used": list(context.keys()) if context else []
                })
            
            elif data.get("type") == "command":
                # Handle special commands
                command = data.get("command", "").lower()
                
                if command == "get_predictions":
                    predictions = await prediction_service.get_congestion_predictions(limit=10)
                    await websocket.send_json({
                        "type": "data",
                        "data_type": "predictions",
                        "count": len(predictions),
                        "preview": predictions[:3],
                        "timestamp": datetime.utcnow().isoformat()
                    })
                
                elif command == "get_uptime":
                    uptime = await prediction_service.get_uptime_predictions(limit=10)
                    await websocket.send_json({
                        "type": "data",
                        "data_type": "uptime",
                        "count": len(uptime),
                        "preview": uptime[:3],
                        "timestamp": datetime.utcnow().isoformat()
                    })
                
                elif command == "get_alerts":
                    alerts = alert_service.get_alerts(limit=10)
                    await websocket.send_json({
                        "type": "data",
                        "data_type": "alerts",
                        "count": len(alerts),
                        "alerts": alerts,
                        "timestamp": datetime.utcnow().isoformat()
                    })
                
                elif command == "trigger_predictions":
                    await prediction_service.trigger_predictions()
                    await websocket.send_json({
                        "type": "system",
                        "message": "✅ Predictions triggered successfully",
                        "timestamp": datetime.utcnow().isoformat()
                    })
    
    except WebSocketDisconnect:
        alert_service.unregister_websocket(websocket)
        logger.info("❌ Chatbot connection closed")
    except Exception as e:
        logger.error(f"❌ WebSocket error: {e}")
        alert_service.unregister_websocket(websocket)
