"""
Deployment & Setup Utilities
Commands for deploying and managing the Ops Copilot system
"""

import logging
import sys
from typing import Dict, Optional
from datetime import datetime

from ops_copilot.config_loader import config_loader, validate_and_log_environment
from ops_copilot.db.engine import db_engine
from ops_copilot.db.models import Base, Station, Charger, Alert
from main import health_check

logger = logging.getLogger(__name__)


class DeploymentManager:
    """Manages deployment and initialization tasks"""
    
    @staticmethod
    def init_database(create_tables: bool = True, seed_data: bool = False) -> bool:
        """
        Initialize database
        
        Args:
            create_tables: Create all ORM tables
            seed_data: Add sample stations and chargers
        
        Returns:
            Success status
        """
        try:
            logger.info("Initializing database...")
            
            engine = db_engine.get_engine()
            
            if create_tables:
                logger.info("Creating tables...")
                Base.metadata.create_all(engine)
                logger.info("✓ Tables created/verified")
            
            if seed_data:
                logger.info("Seeding sample data...")
                with db_engine.session_generator() as session:
                    # Check if data already exists
                    station_count = session.query(Station).count()
                    
                    if station_count == 0:
                        stations = [
                            Station(
                                station_id=f'station_{i:03d}',
                                location=f'Location {i}',
                                latitude=40.7128 + (i * 0.01),
                                longitude=-74.0060 + (i * 0.01),
                                capacity=10 + (i * 2)
                            )
                            for i in range(1, 6)
                        ]
                        for station in stations:
                            session.add(station)
                        session.commit()
                        
                        chargers = []
                        for station in stations:
                            for j in range(3):
                                chargers.append(
                                    Charger(
                                        device_id=f'{station.station_id}_charger_{j:02d}',
                                        station_id=station.station_id,
                                        device_type='FastCharge_v2',
                                        is_active=True
                                    )
                                )
                        for charger in chargers:
                            session.add(charger)
                        session.commit()
                        
                        logger.info(f"✓ Created {len(stations)} stations and {len(chargers)} chargers")
                    else:
                        logger.info(f"Database already seeded ({station_count} stations found)")
            
            logger.info("✓ Database initialization complete")
            return True
        
        except Exception as e:
            logger.error(f"Database initialization failed: {e}", exc_info=True)
            return False
    
    @staticmethod
    def run_health_check(verbose: bool = True) -> Dict:
        """Run comprehensive health check"""
        logger.info("Running system health check...")
        
        if verbose:
            validate_and_log_environment()
        
        health = health_check()
        
        logger.info("\nSystem Health:")
        logger.info(f"  Database: {'✓' if health.get('database') else '✗'}")
        logger.info(f"  Models: {'✓' if health.get('models') else '✗'}")
        logger.info(f"  Bedrock: {'✓' if health.get('bedrock') else '✗'}")
        logger.info(f"  Status: {'✓ HEALTHY' if health.get('healthy') else '⚠ DEGRADED'}")
        
        return health
    
    @staticmethod
    def show_stats() -> Dict:
        """Show database statistics"""
        try:
            with db_engine.session_generator() as session:
                stats = {
                    'stations': session.query(Station).count(),
                    'chargers': session.query(Charger).count(),
                    'active_alerts': session.query(Alert).filter(Alert.is_acknowledged == False).count(),
                    'total_alerts': session.query(Alert).count(),
                    'timestamp': datetime.utcnow().isoformat()
                }
                
                logger.info("\nDatabase Statistics:")
                logger.info(f"  Stations: {stats['stations']}")
                logger.info(f"  Chargers: {stats['chargers']}")
                logger.info(f"  Active Alerts: {stats['active_alerts']}")
                logger.info(f"  Total Alerts: {stats['total_alerts']}")
                
                return stats
        
        except Exception as e:
            logger.error(f"Could not retrieve stats: {e}")
            return {}
    
    @staticmethod
    def reset_database(confirm: bool = False) -> bool:
        """
        Drop all tables and reinitialize
        WARNING: Destructive operation!
        """
        if not confirm:
            logger.warning("Reset requires confirmation. Pass confirm=True")
            return False
        
        try:
            logger.warning("⚠️  DROPPING ALL TABLES...")
            engine = db_engine.get_engine()
            Base.metadata.drop_all(engine)
            logger.warning("✓ All tables dropped")
            
            logger.info("Reinitializing database...")
            return DeploymentManager.init_database(create_tables=True, seed_data=True)
        
        except Exception as e:
            logger.error(f"Reset failed: {e}", exc_info=True)
            return False


def cli_main():
    """Command-line interface for deployment tasks"""
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    if len(sys.argv) < 2:
        print_help()
        return
    
    command = sys.argv[1].lower()
    
    if command == "init":
        seed = "--seed" in sys.argv
        DeploymentManager.init_database(create_tables=True, seed_data=seed)
    
    elif command == "health":
        DeploymentManager.run_health_check(verbose=True)
    
    elif command == "stats":
        DeploymentManager.show_stats()
    
    elif command == "reset":
        confirm = "--confirm" in sys.argv
        if not confirm:
            print("⚠️  Reset is destructive. Use: ops-copilot reset --confirm")
            return
        DeploymentManager.reset_database(confirm=True)
    
    elif command == "validate":
        validate_and_log_environment()
    
    else:
        print(f"Unknown command: {command}")
        print_help()


def print_help():
    """Print CLI help"""
    help_text = """
Ops Copilot Deployment Manager

Commands:
  init              Initialize database (create tables)
  init --seed       Initialize database with sample data
  health            Run full health check
  stats             Show database statistics
  reset --confirm   ⚠️  Drop all tables and reinitialize (DESTRUCTIVE)
  validate          Validate environment variables and AWS access

Examples:
  python -m ops_copilot.setup init
  python -m ops_copilot.setup init --seed
  python -m ops_copilot.setup health
  python -m ops_copilot.setup validate
    """
    print(help_text)


if __name__ == "__main__":
    cli_main()
