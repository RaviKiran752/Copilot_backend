
import requests
import json
import time

def test_prediction_service():
    url = "http://localhost:8001/orchestrate"
    
    payload = {
        "station_data": [
            {
                "timestamp": "2023-10-27T10:00:00Z",
                "stationID": "ST_001",
                "avg_soc": 45.0,
                "location": "Downtown",
                "swap_rate": 5.0, # High swap rate
                "vehicle_count": 15,
                "available_inventory": 2, # Low inventory -> Congestion
                "congestion": "HIGH"
            }
        ],
        "soc_data": []
    }
    
    print(f"Testing Prediction Service at {url}...")
    try:
        response = requests.post(url, json=payload, timeout=30)
        if response.status_code == 200:
            result = response.json()
            print("\n✅ PREDICTION SUCCESS!")
            
            # Verify RSS
            rss = result.get("rss_context", {})
            print(f"\n📰 RSS Config: {rss.get('status')} | Items: {len(rss.get('news', []))}")
            if rss.get('news'):
                print(f"   Example: {rss['news'][0]['title']}")
            
            # Verify Context
            ctx = result.get("db_context", {})
            print(f"\n📚 DB Context: {ctx.get('status')} | Stations: {len(ctx.get('history', []))}")
            
            # Verify Reasoning
            reasoning = result.get("reasoning", "")
            print(f"\n🧠 Logic/Reasoning:\n{reasoning}")
            
        else:
            print(f"❌ Failed: {response.status_code} - {response.text}")
    except Exception as e:
        print(f"❌ Connection Error: {e}")

if __name__ == "__main__":
    time.sleep(5) # Wait for services to be up
    test_prediction_service()
