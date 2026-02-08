"""
Main Orchestrator for Ops Copilot
Central coordinator that runs all agents, rules, and generates recommendations
"""

import logging
import json
from datetime import datetime
from typing import Dict, List, Optional
import time

from ops_copilot.db.engine import db_engine
from ops_copilot.db.queries import ExecutionLogQueries, StationQueries
from ops_copilot.agents.congestion_agent import CongestionAgent
from ops_copilot.agents.soc_uptime_agent import SOCUptimeAgent
from ops_copilot.agents.inventory_agent import InventoryAgent
from ops_copilot.alerts.alert_manager import AlertManager
from ops_copilot.reasoning.bedrock_claude import BedrockClaude

logger = logging.getLogger(__name__)


class OpsCopilotOrchestrator:
    """Main orchestrator for the AI Operations Copilot"""
    
    def __init__(self):
        self.congestion_agent = CongestionAgent()
        self.uptime_agent = SOCUptimeAgent()
        self.inventory_agent = InventoryAgent()
        self.alert_manager = AlertManager()
        self.bedrock = BedrockClaude()
    
    def health_check(self) -> Dict:
        """Check system health"""
        health = {
            'timestamp': datetime.utcnow().isoformat(),
            'database': False,
            'models': False,
            'bedrock': False
        }
        
        # Check database
        try:
            db_engine.health_check()
            health['database'] = True
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
        
        # Check models
        try:
            health['models'] = (self.congestion_agent.model is not None and 
                               self.uptime_agent.model is not None)
        except Exception as e:
            logger.error(f"Model health check failed: {e}")
        
        # Check Bedrock
        try:
            health['bedrock'] = self.bedrock.client is not None
        except Exception as e:
            logger.error(f"Bedrock health check failed: {e}")
        
        health['healthy'] = all([health['database'], health['models']])
        
        return health
    
    def run_full_prediction_cycle(self, station_data: Dict, device_data: Dict) -> Dict:
        """
        Run complete prediction cycle:
        1. Predict congestion
        2. Predict uptime
        3. Forecast inventory
        4. Apply alert rules
        5. Generate recommendations
        6. Return full report
        """
        
        cycle_start = time.time()
        logger.info("=" * 80)
        logger.info("OPS COPILOT: Starting full prediction cycle")
        logger.info("=" * 80)
        
        results = {
            'timestamp': datetime.utcnow().isoformat(),
            'cycle_status': 'running',
            'predictions': {},
            'alerts': {},
            'recommendations': {},
            'report': {}
        }
        
        try:
            # 1. PREDICTIONS
            logger.info("Step 1: Running agent predictions...")
            
            # Congestion predictions
            congestion_results = self.congestion_agent.run(station_data)
            logger.info(f"  ✓ Congestion: {len(congestion_results)} predictions")
            results['predictions']['congestion'] = {
                'count': len(congestion_results),
                'results': [
                    {
                        'station_id': r.station_id,
                        'congestion': r.predicted_congestion,
                        'risk': r.risk_level,
                        'confidence': r.confidence
                    }
                    for r in congestion_results
                ]
            }
            
            # Uptime predictions
            uptime_results = self.uptime_agent.run(device_data)
            logger.info(f"  ✓ Uptime: {len(uptime_results)} predictions")
            results['predictions']['uptime'] = {
                'count': len(uptime_results),
                'results': [
                    {
                        'device_id': r.device_id,
                        'uptime': r.predicted_uptime,
                        'soc': r.predicted_soc,
                        'risk': r.risk_level,
                        'confidence': r.confidence
                    }
                    for r in uptime_results
                ]
            }
            
            # Inventory forecasts
            inventory_results = self.inventory_agent.run(station_data)
            logger.info(f"  ✓ Inventory: {len(inventory_results)} forecasts")
            results['predictions']['inventory'] = {
                'count': len(inventory_results),
                'results': [
                    {
                        'station_id': r.station_id,
                        'imbalance': r.forecast_imbalance,
                        'available': r.available_inventory,
                        'needed': r.needed_inventory,
                        'confidence': r.confidence
                    }
                    for r in inventory_results
                ]
            }
            
            # 2. ALERTS
            logger.info("Step 2: Evaluating alert rules...")
            alert_results = self.alert_manager.process_agent_outputs(
                congestion=congestion_results,
                uptime=uptime_results,
                inventory=inventory_results
            )
            logger.info(f"  ✓ Alerts: {alert_results['alerts_created']} created, "
                       f"{alert_results['active_alerts']} active, "
                       f"{alert_results['critical_alerts']} critical")
            results['alerts'] = {
                'created': alert_results['alerts_created'],
                'active': alert_results['active_alerts'],
                'critical': alert_results['critical_alerts'],
                'by_type': alert_results['stats']
            }
            
            # 3. RECOMMENDATIONS
            logger.info("Step 3: Generating recommendations...")
            recommendations = self._generate_recommendations(
                congestion_results,
                uptime_results,
                inventory_results
            )
            logger.info(f"  ✓ Recommendations: {len(recommendations)} generated")
            results['recommendations'] = {
                'count': len(recommendations),
                'by_type': {}
            }
            for rec in recommendations:
                rec_type = rec.get('type', 'unknown')
                results['recommendations']['by_type'][rec_type] = \
                    results['recommendations']['by_type'].get(rec_type, 0) + 1
            
            # 4. REPORT
            logger.info("Step 4: Generating ops report...")
            ops_report = self.bedrock.generate_ops_report({
                'active_alerts': alert_results['active_alerts'],
                'critical_alerts': alert_results['critical_alerts'],
                'high_congestion_stations': sum(1 for r in congestion_results if r.risk_level in ['HIGH', 'CRITICAL']),
                'low_uptime_devices': sum(1 for r in uptime_results if r.risk_level in ['HIGH', 'CRITICAL']),
                'inventory_issues': sum(1 for r in inventory_results if r.forecast_imbalance > 0.6)
            })
            logger.info(f"  ✓ Report generated")
            results['report'] = {
                'summary': ops_report,
                'generated_at': datetime.utcnow().isoformat()
            }
            
            results['cycle_status'] = 'success'
        
        except Exception as e:
            logger.error(f"Prediction cycle error: {e}", exc_info=True)
            results['cycle_status'] = 'error'
            results['error'] = str(e)
        
        finally:
            cycle_duration = time.time() - cycle_start
            results['cycle_duration_seconds'] = cycle_duration
            
            # Log execution
            with db_engine.session_generator() as session:
                ExecutionLogQueries.save_execution(
                    session=session,
                    task_name="full_prediction_cycle",
                    status=results['cycle_status'].upper(),
                    message=f"Completed in {cycle_duration:.1f}s",
                    output_data=json.dumps(results, default=str),
                    duration_ms=int(cycle_duration * 1000)
                )
            
            logger.info(f"Cycle completed in {cycle_duration:.1f}s with status: {results['cycle_status']}")
            logger.info("=" * 80)
        
        return results
    
    def _generate_recommendations(self, congestion, uptime, inventory) -> List[Dict]:
        """Generate operational recommendations based on predictions"""
        recommendations = []
        
        try:
            with db_engine.session_generator() as session:
                # REROUTE recommendations for high congestion
                for pred in congestion:
                    if pred.risk_level in ['HIGH', 'CRITICAL']:
                        nearby_stations = StationQueries.get_nearby_stations(
                            session, 0, 0  # Would use actual lat/lon
                        )
                        
                        if nearby_stations:
                            nearby_ids = [s.station_id for s in nearby_stations[:3]]
                            recommendation = {
                                'type': 'REROUTE',
                                'station_id': pred.station_id,
                                'action': f"Reroute drivers to {', '.join(nearby_ids)}",
                                'reason': f"High congestion ({pred.predicted_congestion:.0%})",
                                'confidence': pred.confidence,
                                'priority': 'CRITICAL' if pred.risk_level == 'CRITICAL' else 'HIGH'
                            }
                            recommendations.append(recommendation)
                
                # ESCALATE recommendations for low uptime
                for pred in uptime:
                    if pred.risk_level in ['HIGH', 'CRITICAL']:
                        recommendation = {
                            'type': 'ESCALATE',
                            'device_id': pred.device_id,
                            'action': 'Escalate to maintenance team for inspection',
                            'reason': f"Low uptime forecast ({pred.predicted_uptime:.0%})",
                            'confidence': pred.confidence,
                            'priority': 'CRITICAL' if pred.risk_level == 'CRITICAL' else 'HIGH'
                        }
                        recommendations.append(recommendation)
                
                # REBALANCE recommendations for inventory imbalance
                for forecast in inventory:
                    if forecast.forecast_imbalance > 0.65:
                        recommendation = {
                            'type': 'REBALANCE',
                            'station_id': forecast.station_id,
                            'action': f"Schedule inventory transfer: {forecast.needed_inventory - forecast.available_inventory} units",
                            'reason': f"High inventory imbalance ({forecast.forecast_imbalance:.0%})",
                            'confidence': forecast.confidence,
                            'priority': 'HIGH' if forecast.forecast_imbalance > 0.8 else 'MEDIUM'
                        }
                        recommendations.append(recommendation)
        
        except Exception as e:
            logger.error(f"Error generating recommendations: {e}")
        
        return recommendations


# Singleton instance
orchestrator = OpsCopilotOrchestrator()


def run_full_cycle(station_data: Dict, device_data: Dict) -> Dict:
    """Entry point for full prediction cycle"""
    return orchestrator.run_full_prediction_cycle(station_data, device_data)


def health_check() -> Dict:
    """Entry point for health check"""
    return orchestrator.health_check()
