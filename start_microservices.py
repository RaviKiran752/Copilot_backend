
import subprocess
import time
import sys
import os

def start_service(name, path, port):
    print(f"Starting {name} on port {port}...")
    # Assumes python is available in path
    cmd = [sys.executable, path]
    return subprocess.Popen(cmd, cwd=os.path.dirname(path))

def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    
    services = [
        ("Alert Service", os.path.join(base_dir, "microservices/alert_service/main.py"), 8002),
        ("Prediction Service", os.path.join(base_dir, "microservices/prediction_service/main.py"), 8001),
        ("Orchestrator Service", os.path.join(base_dir, "microservices/orchestrator_service/main.py"), 8000),
    ]
    
    processes = []
    
    try:
        for name, path, port in services:
            p = start_service(name, path, port)
            processes.append(p)
            time.sleep(2) # Wait a bit for startup
            
        print("\nAll microservices started!")
        print("Press Ctrl+C to stop all services.")
        
        # Keep alive
        while True:
            time.sleep(1)
            # Check if any died
            for i, p in enumerate(processes):
                if p.poll() is not None:
                    print(f"FAILED: {services[i][0]} died! Exiting...")
                    raise KeyboardInterrupt
                    
    except KeyboardInterrupt:
        print("\nStopping all services...")
        for p in processes:
            p.terminate()
            
if __name__ == "__main__":
    main()
