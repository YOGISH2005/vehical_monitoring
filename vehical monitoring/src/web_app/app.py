"""
Web application routes for Vehicle Monitoring System
"""
from flask import Blueprint, render_template, request, jsonify, redirect, url_for
from datetime import datetime
from src.database.firebase_client import firebase_client
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

def create_web_app() -> Blueprint:
    """Create and configure web application routes"""
    
    web = Blueprint('web', __name__)
    
    @web.route('/')
    def index():
        """Main dashboard page"""
        try:
            # Get system statistics
            stats = firebase_client.get_statistics()

            # Get demo vehicle data
            demo_vehicle_id = "DEMO_VEHICLE_001"
            recent_data = firebase_client.get_latest_sensor_data(demo_vehicle_id, 5)
            alerts = firebase_client.get_active_alerts(demo_vehicle_id)

            # Create simple HTML response for now
            html = f"""
            <!DOCTYPE html>
            <html>
            <head>
                <title>Vehicle Engine Health Monitoring</title>
                <meta charset="UTF-8">
                <meta name="viewport" content="width=device-width, initial-scale=1.0">
                <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
                <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
            </head>
            <body>
                <nav class="navbar navbar-expand-lg navbar-dark bg-primary">
                    <div class="container">
                        <a class="navbar-brand" href="/">
                            <i class="fas fa-car"></i> Vehicle Monitor
                        </a>
                        <ul class="navbar-nav ms-auto">
                            <li class="nav-item">
                                <a class="nav-link" href="/api/health">API Health</a>
                            </li>
                            <li class="nav-item">
                                <a class="nav-link" href="/simulate">Simulate Data</a>
                            </li>
                        </ul>
                    </div>
                </nav>

                <div class="container mt-4">
                    <h1><i class="fas fa-tachometer-alt"></i> Vehicle Health Dashboard</h1>

                    <div class="alert alert-success">
                        <i class="fas fa-check-circle"></i> System is running successfully!
                        <br><strong>API Status:</strong> {stats['connected']}
                        <br><strong>Total Records:</strong> {stats['total_sensor_records']}
                        <br><strong>Active Alerts:</strong> {stats['total_alerts']}
                    </div>

                    <div class="row">
                        <div class="col-md-6">
                            <div class="card">
                                <div class="card-header">
                                    <h5><i class="fas fa-car"></i> Vehicle Status - {demo_vehicle_id}</h5>
                                </div>
                                <div class="card-body">
                                    {'<p>Recent sensor data available!</p>' if recent_data else '<p>No sensor data yet. Use the simulation to generate data.</p>'}
                                    {f'<p><strong>Latest readings:</strong> {len(recent_data)} data points</p>' if recent_data else ''}
                                </div>
                            </div>
                        </div>

                        <div class="col-md-6">
                            <div class="card">
                                <div class="card-header">
                                    <h5><i class="fas fa-bell"></i> Active Alerts</h5>
                                </div>
                                <div class="card-body">
                                    {'<div class="alert alert-warning">Active alerts detected!</div>' if alerts else '<div class="alert alert-success">No active alerts</div>'}
                                    <p><strong>Alert Count:</strong> {len(alerts)}</p>
                                </div>
                            </div>
                        </div>
                    </div>

                    <div class="mt-4">
                        <h3>API Endpoints</h3>
                        <ul class="list-group">
                            <li class="list-group-item">
                                <strong>GET /api/health</strong> - System health check
                            </li>
                            <li class="list-group-item">
                                <strong>GET /api/sensor-data/DEMO_VEHICLE_001</strong> - Get vehicle sensor data
                            </li>
                            <li class="list-group-item">
                                <strong>GET /api/alerts/DEMO_VEHICLE_001</strong> - Get vehicle alerts
                            </li>
                            <li class="list-group-item">
                                <strong>POST /api/simulate-data/DEMO_VEHICLE_001</strong> - Generate test data
                            </li>
                        </ul>
                    </div>
                </div>

                <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/js/bootstrap.bundle.min.js"></script>
                <script>
                    // Auto-refresh every 30 seconds
                    setTimeout(() => location.reload(), 30000);
                </script>
            </body>
            </html>
            """
            return html

        except Exception as e:
            logger.error(f"Error loading dashboard: {e}")
            return f"<h1>Error</h1><p>{str(e)}</p><a href='/api/health'>Check API Health</a>"
    
    @web.route('/vehicle/<vehicle_id>')
    def vehicle_details(vehicle_id: str):
        """Vehicle details page"""
        try:
            # Get vehicle profile
            profile = firebase_client.get_vehicle_profile(vehicle_id)
            
            if not profile:
                return render_template('error.html', 
                                     error=f'Vehicle {vehicle_id} not found')
            
            # Get recent sensor data
            recent_data = firebase_client.get_latest_sensor_data(vehicle_id, 20)
            
            # Get alerts
            alerts = firebase_client.get_active_alerts(vehicle_id)
            
            return render_template('vehicle_details.html',
                                 profile=profile,
                                 recent_data=recent_data,
                                 alerts=alerts,
                                 vehicle_id=vehicle_id)
        except Exception as e:
            logger.error(f"Error loading vehicle details: {e}")
            return render_template('error.html', error=str(e))
    
    @web.route('/alerts')
    def alerts_page():
        """Alerts management page"""
        try:
            # For demo, show alerts for demo vehicle
            demo_vehicle_id = "DEMO_VEHICLE_001"
            alerts = firebase_client.get_active_alerts(demo_vehicle_id)
            
            return render_template('alerts.html',
                                 alerts=alerts,
                                 vehicle_id=demo_vehicle_id)
        except Exception as e:
            logger.error(f"Error loading alerts page: {e}")
            return render_template('error.html', error=str(e))
    
    @web.route('/analytics')
    def analytics_page():
        """Analytics and insights page"""
        try:
            # For demo, show analytics for demo vehicle
            demo_vehicle_id = "DEMO_VEHICLE_001"
            recent_data = firebase_client.get_latest_sensor_data(demo_vehicle_id, 50)
            
            # Calculate basic analytics
            analytics = {
                'total_readings': len(recent_data),
                'avg_temperature': 0,
                'avg_voltage': 0,
                'fuel_trend': 'stable',
                'health_score': 85
            }
            
            if recent_data:
                temps = [r['sensors'].get('temperature', 0) for r in recent_data if 'sensors' in r]
                voltages = [r['sensors'].get('voltage', 0) for r in recent_data if 'sensors' in r]
                
                if temps:
                    analytics['avg_temperature'] = sum(temps) / len(temps)
                if voltages:
                    analytics['avg_voltage'] = sum(voltages) / len(voltages)
            
            return render_template('analytics.html',
                                 analytics=analytics,
                                 recent_data=recent_data,
                                 vehicle_id=demo_vehicle_id)
        except Exception as e:
            logger.error(f"Error loading analytics page: {e}")
            return render_template('error.html', error=str(e))
    
    @web.route('/simulate')
    def simulate_page():
        """Simulation control page"""
        return render_template('simulate.html')
    
    @web.route('/api/simulate-data', methods=['POST'])
    def simulate_data():
        """API endpoint to trigger data simulation"""
        try:
            from src.sensors.sensor_simulator import SensorSimulator
            from src.ml_models.anomaly_detector import AnomalyDetector
            
            simulator = SensorSimulator()
            detector = AnomalyDetector()
            
            # Get parameters
            data = request.get_json() or {}
            include_anomaly = data.get('include_anomaly', False)
            vehicle_id = data.get('vehicle_id', 'DEMO_VEHICLE_001')
            
            # Generate data
            simulated_data = simulator.generate_data(include_anomaly)
            simulated_data['vehicle_id'] = vehicle_id
            
            # Store data
            success = firebase_client.store_sensor_data(simulated_data)
            
            if not success:
                return jsonify({'error': 'Failed to store data'}), 500
            
            # Detect anomalies
            anomaly_result = detector.detect_anomaly(simulated_data)
            
            return jsonify({
                'status': 'success',
                'data': simulated_data,
                'anomaly_result': anomaly_result
            })
            
        except Exception as e:
            logger.error(f"Error in data simulation: {e}")
            return jsonify({'error': str(e)}), 500
    
    return web
