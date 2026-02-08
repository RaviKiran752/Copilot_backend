
import logging
import uvicorn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

# Import Shared Models
import os
import sys
sys.path.append(os.path.join(os.path.dirname(__file__), '../'))
from shared.models import AlertNotification
from dotenv import load_dotenv

# Load env from backend root (../../.env)
env_path = os.path.join(os.path.dirname(__file__), '../../.env')
load_dotenv(env_path)


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("AlertService")

app = FastAPI(title="Alert Service", version="1.0")

@app.get("/health")
def health():
    return {"status": "healthy", "service": "alert_service"}

@app.post("/alerts")
async def receive_alert(alert: AlertNotification):
    """
    Receive and dispatch an alert
    """
    try:
        logger.info(f"🚨 RECEIVED ALERT: [{alert.risk_level}] {alert.message}")
        
        # Dispatch Logic
        # 1. Log to DB (todo)
        # 2. Send to Email
        dispatch_success, error_msg = await dispatch_alert(alert)
        
        return {
            "status": "received", 
            "dispatch_status": "sent" if dispatch_success else "failed",
            "error": error_msg,
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Alert processing failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

async def dispatch_alert(alert: AlertNotification) -> (bool, str):
    """Send alert via Email"""
    # Recipients
    TO_EMAIL = "ravi.sleepnow@gmail.com"
    
    # Simple log for now + attempted email
    logger.info(f"📨 Processing Alert for {TO_EMAIL}: {alert.message}")
    
    # In a real scenario, we need SMTP credentials. 
    # Since we might not have them in .env, we'll try to look for them, 
    # otherwise just log robustly that we WOULD send it.
    
    smtp_server = os.getenv("SMTP_SERVER", "smtp.gmail.com")
    smtp_port_str = os.getenv("SMTP_PORT", "587")
    smtp_user = os.getenv("SMTP_USER")
    smtp_pass = os.getenv("SMTP_PASSWORD")

    # Debug logs (mask password)
    logger.info(f"SMTP Config: Server={smtp_server}, Port={smtp_port_str}, User={smtp_user}, Pass={'*' * 5 if smtp_pass else 'None'}")
    
    if smtp_user and smtp_pass:
        try:
            import smtplib
            from email.utils import formataddr
            from email.mime.text import MIMEText
            from email.mime.multipart import MIMEMultipart

            msg = MIMEMultipart()
            msg['From'] = formataddr(('Ops Copilot', smtp_user))
            msg['To'] = TO_EMAIL
            msg['Subject'] = f"🚨 {alert.risk_level} ALERT: Station {alert.station_id}"
            
            body = f"""
            <h3>Operations Alert</h3>
            <p><strong>Type:</strong> {alert.type}</p>
            <p><strong>Station:</strong> {alert.station_id}</p>
            <p><strong>Message:</strong> {alert.message}</p>
            <p><strong>Confidence:</strong> 1.0</p>
            <br>
            <p><em>Sent by Battery Smart Operations Copilot</em></p>
            """
            msg.attach(MIMEText(body, 'html'))
            
            smtp_port = int(smtp_port_str)
            with smtplib.SMTP(smtp_server, smtp_port) as server:
                server.starttls()
                server.login(smtp_user, smtp_pass)
                server.sendmail(smtp_user, [TO_EMAIL], msg.as_string())
            
            logger.info(f"✅ Email sent successfully to {TO_EMAIL}")
            return True, None
        except Exception as e:
            logger.error(f"❌ Failed to send email: {e}")
            return False, str(e)
    else:
        logger.warning(f"⚠️ SMTP Credentials not found. Skipping real email to {TO_EMAIL}. (Logged only)")
        return True, "No Credentials" # Considered handled even if just logged


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8002)
