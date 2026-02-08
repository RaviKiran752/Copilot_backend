import logging
import requests

try:
    import feedparser
except ImportError:
    feedparser = None

from typing import Dict, List, Any
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

class RSSAgent:
    """
    Fetches external context from RSS feeds (EV news, Grid status).
    """
    def __init__(self, feed_urls: List[str] = None):
        self.feed_urls = feed_urls or [
            "https://news.google.com/rss/search?q=EV+charging+outage+India",
            "https://news.google.com/rss/search?q=Power+grid+failure+India"
        ]
    
    def fetch_context(self) -> Dict[str, Any]:
        """Fetch and summarize latest news"""
        news_items = []
        try:
            for url in self.feed_urls:
                try:
                    # Try using feedparser if available
                    import feedparser
                    feed = feedparser.parse(url)
                    for entry in feed.entries[:3]:
                        news_items.append({
                            "title": entry.title,
                            "link": entry.link,
                            "published": entry.get("published", "")
                        })
                except ImportError:
                    # Fallback to requests + simple XML parse (very basic)
                    resp = requests.get(url, timeout=5)
                    if resp.status_code == 200:
                        # minimal parsing
                        content = resp.text
                        items = content.split("<item>")
                        for item in items[1:4]:
                            title = item.split("<title>")[1].split("</title>")[0]
                            news_items.append({"title": title, "source": "RSS (Raw)"})
        except Exception as e:
            logger.error(f"RSS Fetch Error: {e}")
            return {"status": "error", "error": str(e)}
        
        logger.info(f"✅ RSS Agent found {len(news_items)} news items")
        return {
            "status": "success",
            "news": news_items,
            "timestamp": datetime.utcnow().isoformat()
        }

class ContextRetriever:
    """
    Fetches deep historical context from DB for In-Context Learning.
    """
    def __init__(self, adapter=None):
        self.adapter = adapter
    
    def fetch_history(self, station_ids: List[str]) -> Dict[str, Any]:
        """
        Fetch historical stats for given stations (last 7 days).
        This provides baseline for the LLM.
        """
        history = {}
        logger.info(f"Fetching history for IDs: {station_ids}")
        conn = None
        try:
            import os
            import psycopg2
            from psycopg2.extras import RealDictCursor
            
            db_url = os.getenv("DATABASE_URL")
            if not db_url:
                raise ValueError("DATABASE_URL not found in environment")
                
            conn = psycopg2.connect(db_url)
            cur = conn.cursor(cursor_factory=RealDictCursor)
            
            # Query for last 7 days of SOC data to calculate averages
            query = """
                SELECT 
                    "deviceId", 
                    AVG(soc) as avg_soc,
                    COUNT(*) as data_points
                FROM public.soc_data
                WHERE "deviceId" = ANY(%s)
                AND to_timestamp(ts, 'YYYY-MM-DD HH24:MI:SS') > NOW() - INTERVAL '7 days'
                GROUP BY "deviceId"
            """
            
            # Map station IDs to potential device IDs (or just query assuming they match)
            # For this MVP, we assume station_id correlates or we just query what matches
            cur.execute(query, (station_ids,))
            results = cur.fetchall()
            
            found_ids = set()
            for row in results:
                sid = row['deviceId']
                found_ids.add(sid)
                history[sid] = {
                    "avg_weekly_soc": float(round(row['avg_soc'], 2)),
                    "data_points": row['data_points'],
                    "status": "Active"
                }
            
            # Fill missing with basic info
            for sid in station_ids:
                if sid not in found_ids:
                     history[sid] = {"status": "No recent data"}
            
            logger.info(f"✅ Context Retriever fetched DB history for {len(found_ids)} stations")
            
        except Exception as e:
            # Check for "relation does not exist" which means table is missing
            if "relation" in str(e) and "does not exist" in str(e):
                logger.warning(f"⚠️ DB Table missing (soc_data). Skipping context. Error: {e}")
                return {"status": "skipped", "history": {}, "reason": "Table missing"}
            
            logger.error(f"Context Fetch Error: {e}")
            # Fallback to mock if DB fails, so we don't crash
            return {"status": "error", "error": str(e), "fallback": True}
        finally:
            if conn:
                conn.close()
            
        return {
            "status": "success",
            "history": history,
            "timestamp": datetime.utcnow().isoformat()
        }
