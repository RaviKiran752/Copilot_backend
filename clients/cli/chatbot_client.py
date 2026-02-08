#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
WebSocket Chatbot Client for Operations Copilot
Real-time AI assistant for battery swap station operations
"""

import asyncio
import json
import logging
from datetime import datetime
import websockets

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ChatbotClient:
    """WebSocket client for Operations Copilot chatbot"""
    
    def __init__(self, url: str = "ws://localhost:8000/ws/chat"):
        self.url = url
        self.websocket = None
        self.running = False
    
    async def connect(self):
        """Connect to WebSocket server"""
        try:
            self.websocket = await websockets.connect(self.url)
            self.running = True
            logger.info(f"✅ Connected to {self.url}")
            
            # Receive welcome message
            welcome = await self.websocket.recv()
            msg = json.loads(welcome)
            print(f"\n🤖 Assistant: {msg['message']}\n")
            
        except Exception as e:
            logger.error(f"❌ Connection failed: {e}")
            self.running = False
    
    async def send_message(self, message: str):
        """Send message to chatbot"""
        try:
            data = {
                "type": "message",
                "message": message,
                "timestamp": datetime.utcnow().isoformat()
            }
            await self.websocket.send(json.dumps(data))
        except Exception as e:
            logger.error(f"❌ Send failed: {e}")
    
    async def send_command(self, command: str):
        """Send command to chatbot"""
        try:
            data = {
                "type": "command",
                "command": command,
                "timestamp": datetime.utcnow().isoformat()
            }
            await self.websocket.send(json.dumps(data))
        except Exception as e:
            logger.error(f"❌ Command failed: {e}")
    
    async def receive_messages(self):
        """Receive messages from server"""
        try:
            while self.running:
                response = await self.websocket.recv()
                msg = json.loads(response)
                
                if msg["type"] == "message":
                    print(f"🤖 Assistant: {msg['message']}")
                    if msg.get("context_used"):
                        print(f"   📊 Used context: {', '.join(msg['context_used'])}")
                
                elif msg["type"] == "typing":
                    print("   ⏳ Assistant is typing...")
                
                elif msg["type"] == "data":
                    data_type = msg["data_type"]
                    count = msg["count"]
                    print(f"   📈 {data_type.upper()}: {count} items")
                    if "preview" in msg:
                        print(f"   Preview: {json.dumps(msg['preview'][:1], indent=6)}")
                    elif "alerts" in msg:
                        for alert in msg["alerts"]:
                            print(f"   - {alert.get('risk_level', 'N/A')}: {alert.get('message', 'N/A')}")
                
                elif msg["type"] == "alert":
                    alert = msg["data"]
                    print(f"\n🚨 ALERT: {alert.get('risk_level', 'N/A')} - {alert.get('message', 'N/A')}")
                
                elif msg["type"] == "system":
                    print(f"ℹ️  System: {msg['message']}")
                
                print()
        
        except websockets.exceptions.ConnectionClosed:
            logger.info("Connection closed")
            self.running = False
        except Exception as e:
            logger.error(f"❌ Receive error: {e}")
            self.running = False
    
    async def interactive_chat(self):
        """Interactive chat loop"""
        print("\n" + "="*60)
        print("Operations Copilot AI Assistant")
        print("="*60)
        print("Commands: /predictions, /uptime, /alerts, /trigger, /exit")
        print("="*60 + "\n")
        
        loop = asyncio.get_event_loop()
        
        while self.running:
            try:
                # Get user input in non-blocking way
                user_input = await loop.run_in_executor(None, input, "👤 You: ")
                
                if user_input.lower() == "/exit":
                    print("Goodbye!")
                    self.running = False
                    break
                
                elif user_input.startswith("/"):
                    command = user_input[1:]
                    await self.send_command(command)
                
                elif user_input.strip():
                    await self.send_message(user_input)
                
            except KeyboardInterrupt:
                print("\n\nGoodbye!")
                self.running = False
                break
            except Exception as e:
                logger.error(f"❌ Input error: {e}")
    
    async def close(self):
        """Close connection"""
        try:
            self.running = False
            if self.websocket:
                await self.websocket.close()
            logger.info("✅ Connection closed")
        except Exception as e:
            logger.error(f"❌ Close error: {e}")


async def main():
    """Main function"""
    client = ChatbotClient()
    
    try:
        # Connect to server
        await client.connect()
        
        # Start receiving messages in background
        receive_task = asyncio.create_task(client.receive_messages())
        
        # Start interactive chat
        await client.interactive_chat()
        
        # Cancel receive task
        receive_task.cancel()
        try:
            await receive_task
        except asyncio.CancelledError:
            pass
    
    except Exception as e:
        logger.error(f"❌ Error: {e}")
    
    finally:
        await client.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nShutdown...")
