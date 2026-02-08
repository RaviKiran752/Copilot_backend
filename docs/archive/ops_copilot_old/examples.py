"""
Example: Using the Ops Copilot System
Shows how to integrate and run the system end-to-end
"""

import numpy as np
from datetime import datetime
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

from ops_copilot.db.engine import db_engine
from ops_copilot.db.models import Base, Station, Charger
from main import orchestrator, health_check
from ops_copilot.scheduler.inventory_cron import run_inventory_rebalancing


def example_1_health_check():
    """Example 1: Check system health"""
    print("\n" + "="*80)
    print("EXAMPLE 1: System Health Check")
    print("="*80)
    
    health = health_check()
    print(f"Database: {'✓' if health['database'] else '✗'}")
    print(f"Models: {'✓' if health['models'] else '✗'}")
    print(f"Bedrock: {'✓' if health['bedrock'] else '✗'}")
    print(f"Overall: {'HEALTHY' if health['healthy'] else 'DEGRADED'}")


def example_2_database_init():
    """Example 2: Initialize database"""
    print("\n" + "="*80)
    print("EXAMPLE 2: Database Initialization")
    print("="*80)
    
    try:
        engine = db_engine.get_engine()
        Base.metadata.create_all(engine)
        print("✓ All tables created/verified")
        
        # Add sample stations
        with db_engine.session_generator() as session:
            # Check if stations exist
            station_count = session.query(Station).count()
            if station_count == 0:
                print("  Creating sample stations...")
                stations = [
                    Station(
                        station_id='station_001',
                        location='Downtown Hub',
                        latitude=40.7128,
                        longitude=-74.0060,
                        capacity=10
                    ),
                    Station(
                        station_id='station_002',
                        location='Airport Terminal',
                        latitude=40.7614,
                        longitude=-73.9776,
                        capacity=15
                    ),
                    Station(
                        station_id='station_003',
                        location='Harbor District',
                        latitude=40.6892,
                        longitude=-74.0445,
                        capacity=12
                    ),
                ]
                for station in stations:
                    session.add(station)
                session.commit()
                print(f"  ✓ Created {len(stations)} sample stations")
            
            # Add sample chargers
            charger_count = session.query(Charger).count()
            if charger_count == 0:
                print("  Creating sample chargers...")
                chargers = []
                for station_id in ['station_001', 'station_002', 'station_003']:
                    for i in range(3):
                        chargers.append(
                            Charger(
                                device_id=f'{station_id}_charger_{i+1:02d}',
                                station_id=station_id,
                                device_type='FastCharge_v2',
                                is_active=True
                            )
                        )
                for charger in chargers:
                    session.add(charger)
                session.commit()
                print(f"  ✓ Created {len(chargers)} sample chargers")
    
    except Exception as e:
        print(f"✗ Error: {e}")


def example_3_generate_sample_data():
    """Example 3: Generate sample prediction data"""
    print("\n" + "="*80)
    print("EXAMPLE 3: Generate Sample Prediction Data")
    print("="*80)
    
    # Simulate station time series (5 timesteps, 9 features)
    num_stations = 3
    station_data = {}
    for i in range(num_stations):
        station_id = f'station_{i+1:03d}'
        # Create realistic data
        data = np.random.randn(5, 9).astype(np.float32)
        # Normalize to reasonable ranges
        data = np.clip(data, -2, 2)  # Normalized features
        station_data[station_id] = data
    
    print(f"✓ Generated data for {num_stations} stations")
    print(f"  Shape per station: {station_data['station_001'].shape}")
    
    # Simulate device time series (1 timestep, 5 features - sparse data)
    num_devices = 9
    device_data = {}
    for i in range(num_devices):
        device_id = f'charger_{i+1:03d}'
        data = np.random.randn(1, 5).astype(np.float32)
        data = np.clip(data, -2, 2)
        device_data[device_id] = data
    
    print(f"✓ Generated data for {num_devices} chargers")
    print(f"  Shape per device: {device_data['charger_001'].shape}")
    
    return station_data, device_data


def example_4_run_full_cycle():
    """Example 4: Run complete prediction cycle"""
    print("\n" + "="*80)
    print("EXAMPLE 4: Full Prediction Cycle")
    print("="*80)
    
    # Generate sample data
    station_data, device_data = example_3_generate_sample_data()
    
    # Run full cycle
    print("\nRunning full prediction cycle...")
    results = orchestrator.run_full_prediction_cycle(station_data, device_data)
    
    # Print summary
    print(f"\n✓ Cycle completed in {results['cycle_duration_seconds']:.2f}s")
    print(f"  Status: {results['cycle_status']}")
    
    if results['cycle_status'] == 'success':
        print(f"\nPredictions:")
        print(f"  Congestion: {results['predictions']['congestion']['count']}")
        print(f"  Uptime: {results['predictions']['uptime']['count']}")
        print(f"  Inventory: {results['predictions']['inventory']['count']}")
        
        print(f"\nAlerts:")
        print(f"  Created: {results['alerts']['created']}")
        print(f"  Active: {results['alerts']['active']}")
        print(f"  Critical: {results['alerts']['critical']}")
        
        print(f"\nRecommendations:")
        print(f"  Total: {results['recommendations']['count']}")
        for rec_type, count in results['recommendations']['by_type'].items():
            print(f"    {rec_type}: {count}")
        
        if results['report']['summary']:
            print(f"\nOps Report Summary:")
            print(f"  {results['report']['summary'][:200]}...")
    
    return results


def example_5_query_alerts():
    """Example 5: Query alerts from database"""
    print("\n" + "="*80)
    print("EXAMPLE 5: Query Active Alerts")
    print("="*80)
    
    try:
        alerts = orchestrator.alert_manager.get_active_alerts()
        print(f"✓ Found {len(alerts)} active alerts")
        
        if alerts:
            for alert in alerts[:3]:  # Show first 3
                print(f"\n  ID: {alert.id}")
                print(f"  Type: {alert.alert_type}")
                print(f"  Severity: {alert.severity}")
                print(f"  Station: {alert.station_id}")
                print(f"  Message: {alert.message}")
                print(f"  Metric: {alert.metric_value:.1%} (threshold: {alert.threshold:.1%})")
                print(f"  Created: {alert.created_at}")
        
        # Get summary
        summary = orchestrator.alert_manager.get_alert_summary()
        print(f"\n✓ Alert Summary:")
        print(f"  Total Active: {summary['active_count']}")
        print(f"  Critical: {summary['critical_count']}")
        if summary.get('by_type'):
            print(f"  By Type: {summary['by_type']}")
    
    except Exception as e:
        print(f"✗ Error: {e}")


def example_6_run_inventory_scheduler():
    """Example 6: Run inventory rebalancing scheduler"""
    print("\n" + "="*80)
    print("EXAMPLE 6: Inventory Rebalancing Scheduler")
    print("="*80)
    
    print("Running daily inventory rebalancing check...")
    result = run_inventory_rebalancing()
    
    print(f"\n✓ Scheduler completed")
    print(f"  Status: {result['status']}")
    if result['status'] == 'success':
        print(f"  Stations checked: {result['stations_checked']}")
        print(f"  Forecasts: {result['forecasts']}")
        print(f"  Recommendations: {result['recommendations']}")
    else:
        print(f"  Error: {result.get('error', 'Unknown error')}")


def example_7_acknowledge_alert():
    """Example 7: Acknowledge an alert"""
    print("\n" + "="*80)
    print("EXAMPLE 7: Acknowledge Alert")
    print("="*80)
    
    try:
        alerts = orchestrator.alert_manager.get_active_alerts()
        if alerts:
            alert_id = alerts[0].id
            print(f"Acknowledging alert {alert_id}...")
            success = orchestrator.alert_manager.acknowledge_alert(
                alert_id=alert_id,
                acknowledged_by="ops_team@example.com"
            )
            
            if success:
                print(f"✓ Alert acknowledged")
            else:
                print(f"✗ Failed to acknowledge alert")
        else:
            print("No active alerts to acknowledge")
    
    except Exception as e:
        print(f"✗ Error: {e}")


def main():
    """Run all examples"""
    print("\n")
    print("╔" + "="*78 + "╗")
    print("║" + " "*78 + "║")
    print("║" + "  OPS COPILOT - SYSTEM EXAMPLES".center(78) + "║")
    print("║" + " "*78 + "║")
    print("╚" + "="*78 + "╝")
    
    try:
        # Run examples
        example_1_health_check()
        example_2_database_init()
        example_3_generate_sample_data()
        example_4_run_full_cycle()
        example_5_query_alerts()
        example_6_run_inventory_scheduler()
        example_7_acknowledge_alert()
        
        print("\n" + "="*80)
        print("✓ All examples completed successfully!")
        print("="*80 + "\n")
    
    except Exception as e:
        print(f"\n✗ Error running examples: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
