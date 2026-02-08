"""
WebSocket endpoints for real-time communication.
"""
import logging
from datetime import datetime
from typing import Set

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends

from src.api.dependencies import get_backend_service

logger = logging.getLogger(__name__)

router = APIRouter()

# Track active WebSocket connections
active_connections: Set[WebSocket] = set()


@router.websocket("/ws/chat")
async def websocket_chat(websocket: WebSocket):
    """
    WebSocket endpoint for real-time chatbot communication.

    Handles:
    - User messages
    - AI responses via Claude
    - Context-aware predictions
    - Alert notifications
    """
    await websocket.accept()
    active_connections.add(websocket)

    # Get backend service
    from src.api.dependencies import backend_service
    backend = backend_service

    try:
        logger.info("New chatbot connection established")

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
                logger.info(f"User: {user_message}")

                # Send typing indicator
                await websocket.send_json({
                    "type": "typing",
                    "timestamp": datetime.utcnow().isoformat()
                })

                # Gather context based on keywords
                context = {}
                if any(word in user_message.lower() for word in ["predict", "prediction", "congestion"]):
                    context["predictions"] = backend.congestion_agent.run()[:3]
                if any(word in user_message.lower() for word in ["battery", "uptime", "soc", "charge"]):
                    context["uptime"] = backend.uptime_agent.run()[:3]
                if any(word in user_message.lower() for word in ["alert", "critical", "warning"]):
                    context["alerts"] = backend.alerts[-5:]

                # Build prompt for Claude
                prompt = f"User question: {user_message}\n\n"
                if context:
                    prompt += "Context:\n"
                    for key, value in context.items():
                        prompt += f"{key}: {value}\n"
                prompt += "\nProvide a helpful, concise response."

                # Get AI response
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
                command = data.get("command")

                if command == "get_predictions":
                    predictions = backend.congestion_agent.run(limit=10)
                    await websocket.send_json({
                        "type": "data",
                        "data_type": "predictions",
                        "count": len(predictions),
                        "preview": predictions[:3],
                        "timestamp": datetime.utcnow().isoformat()
                    })

                elif command == "get_uptime":
                    uptime = backend.uptime_agent.run(limit=10)
                    await websocket.send_json({
                        "type": "data",
                        "data_type": "uptime",
                        "count": len(uptime),
                        "preview": uptime[:3],
                        "timestamp": datetime.utcnow().isoformat()
                    })

                elif command == "get_alerts":
                    await websocket.send_json({
                        "type": "data",
                        "data_type": "alerts",
                        "count": len(backend.alerts),
                        "alerts": backend.alerts,
                        "timestamp": datetime.utcnow().isoformat()
                    })

    except WebSocketDisconnect:
        logger.info("Chatbot connection closed")
        active_connections.discard(websocket)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        active_connections.discard(websocket)


async def broadcast_alert(alert: dict):
    """
    Broadcast alert to all connected WebSocket clients.

    Args:
        alert: Alert data to broadcast
    """
    for connection in active_connections:
        try:
            await connection.send_json({
                "type": "alert",
                "data": alert,
                "timestamp": datetime.utcnow().isoformat()
            })
        except Exception as e:
            logger.error(f"Broadcast error: {e}")
            active_connections.discard(connection)
