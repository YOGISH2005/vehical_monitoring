"""
User/Driver Application for Vehicle Engine Health Monitoring
Simple interface for vehicle owners to monitor their vehicle health
"""
from flask import Flask, jsonify, request, render_template_string
from datetime import datetime
import sys
import os

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from database.firebase_client import firebase_client
from ml_models.anomaly_detector import AnomalyDetector
from sensors.sensor_simulator import SensorSimulator
from utils.logger import setup_logger

logger = setup_logger(__name__)

app = Flask(__name__)
app.config['SECRET_KEY'] = 'user-app-secret-key'

# Initialize components
anomaly_detector = AnomalyDetector()
sensor_simulator = SensorSimulator()

# User Dashboard Template
USER_DASHBOARD_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>My Vehicle Health - Driver Dashboard</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
    <style>
        .health-score { font-size: 3rem; font-weight: bold; }
        .sensor-card { transition: transform 0.2s; }
        .sensor-card:hover { transform: translateY(-2px); }
        .status-good { color: #28a745; }
        .status-warning { color: #ffc107; }
        .status-danger { color: #dc3545; }
        .alert-critical { border-left: 5px solid #dc3545; }
        .alert-warning { border-left: 5px solid #ffc107; }
    </style>
</head>
<body>
    <nav class="navbar navbar-expand-lg navbar-dark bg-primary">
        <div class="container">
            <a class="navbar-brand" href="/">
                <i class="fas fa-car"></i> My Vehicle Health
            </a>
            <span class="navbar-text text-white">
                <i class="fas fa-user"></i> Driver Dashboard
            </span>
        </div>
    </nav>

    <div class="container mt-4">
        <div class="row">
            <div class="col-12">
                <h1 class="mb-4">
                    <i class="fas fa-tachometer-alt"></i> Vehicle Health Status
                </h1>
            </div>
        </div>

        <!-- Health Score -->
        <div class="row mb-4">
            <div class="col-md-4">
                <div class="card text-center">
                    <div class="card-body">
                        <div class="health-score status-{{ 'good' if health_score >= 80 else 'warning' if health_score >= 60 else 'danger' }}">
                            {{ health_score }}%
                        </div>
                        <h5>Overall Health</h5>
                        <div class="progress">
                            <div class="progress-bar bg-{{ 'success' if health_score >= 80 else 'warning' if health_score >= 60 else 'danger' }}" 
                                 style="width: {{ health_score }}%"></div>
                        </div>
                    </div>
                </div>
            </div>
            
            <div class="col-md-8">
                {% if recent_data %}
                <div class="row">
                    {% set latest = recent_data[0] %}
                    <div class="col-md-4">
                        <div class="card sensor-card">
                            <div class="card-body text-center">
                                <i class="fas fa-battery-half fa-2x mb-2 status-{{ 'good' if latest.sensors.voltage >= 12.0 else 'warning' if latest.sensors.voltage >= 11.5 else 'danger' }}"></i>
                                <h5>{{ "%.1f"|format(latest.sensors.voltage) }}V</h5>
                                <p class="mb-0">Battery</p>
                            </div>
                        </div>
                    </div>
                    <div class="col-md-4">
                        <div class="card sensor-card">
                            <div class="card-body text-center">
                                <i class="fas fa-gas-pump fa-2x mb-2 status-{{ 'good' if latest.sensors.fuel_level >= 25 else 'warning' if latest.sensors.fuel_level >= 10 else 'danger' }}"></i>
                                <h5>{{ "%.0f"|format(latest.sensors.fuel_level) }}%</h5>
                                <p class="mb-0">Fuel</p>
                            </div>
                        </div>
                    </div>
                    <div class="col-md-4">
                        <div class="card sensor-card">
                            <div class="card-body text-center">
                                <i class="fas fa-thermometer-half fa-2x mb-2 status-{{ 'good' if latest.sensors.temperature <= 100 else 'warning' if latest.sensors.temperature <= 110 else 'danger' }}"></i>
                                <h5>{{ "%.0f"|format(latest.sensors.temperature) }}°C</h5>
                                <p class="mb-0">Engine Temp</p>
                            </div>
                        </div>
                    </div>
                </div>
                {% else %}
                <div class="alert alert-info">
                    <i class="fas fa-info-circle"></i> No recent data available. 
                    <a href="/generate-data" class="btn btn-sm btn-primary ms-2">Generate Test Data</a>
                </div>
                {% endif %}
            </div>
        </div>

        <!-- Alerts Section -->
        <div class="row">
            <div class="col-md-8">
                <div class="card">
                    <div class="card-header">
                        <h5><i class="fas fa-exclamation-triangle"></i> Active Alerts</h5>
                    </div>
                    <div class="card-body">
                        {% if alerts %}
                            {% for alert in alerts %}
                            <div class="alert alert-{{ 'danger' if alert.severity == 'high' or alert.severity == 'critical' else 'warning' }} alert-{{ alert.severity }}">
                                <div class="d-flex justify-content-between">
                                    <div>
                                        <strong><i class="fas fa-exclamation-circle"></i> {{ alert.message }}</strong>
                                        <br><small>{{ alert.created_at }}</small>
                                    </div>
                                    <span class="badge bg-{{ 'danger' if alert.severity == 'high' or alert.severity == 'critical' else 'warning' }}">
                                        {{ alert.severity|title }}
                                    </span>
                                </div>
                            </div>
                            {% endfor %}
                        {% else %}
                            <div class="alert alert-success">
                                <i class="fas fa-check-circle"></i> No active alerts. Your vehicle is running smoothly!
                            </div>
                        {% endif %}
                    </div>
                </div>
            </div>
            
            <div class="col-md-4">
                <div class="card">
                    <div class="card-header">
                        <h5><i class="fas fa-tools"></i> Quick Actions</h5>
                    </div>
                    <div class="card-body">
                        <div class="d-grid gap-2">
                            <a href="/generate-data" class="btn btn-primary">
                                <i class="fas fa-play"></i> Generate Test Data
                            </a>
                            <a href="/maintenance-tips" class="btn btn-outline-info">
                                <i class="fas fa-lightbulb"></i> Maintenance Tips
                            </a>
                            <a href="/appointments" class="btn btn-outline-info">
                                <i class="fas fa-calendar-alt"></i> My Appointments
                            </a>
                            <a href="/contact-service" class="btn btn-outline-warning">
                                <i class="fas fa-phone"></i> Contact Service Center
                            </a>
                        </div>
                    </div>
                </div>
                
                <div class="card mt-3">
                    <div class="card-header">
                        <h5><i class="fas fa-chart-line"></i> Quick Stats</h5>
                    </div>
                    <div class="card-body">
                        <p><strong>Total Readings:</strong> {{ stats.total_sensor_records }}</p>
                        <p><strong>System Status:</strong> 
                            <span class="badge bg-{{ 'success' if stats.connected else 'danger' }}">
                                {{ 'Online' if stats.connected else 'Offline' }}
                            </span>
                        </p>
                        <p><strong>Last Updated:</strong> <br><small>{{ current_time }}</small></p>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <footer class="bg-light mt-5 py-3">
        <div class="container text-center">
            <small class="text-muted">Vehicle Engine Health Monitoring - Driver Dashboard</small>
        </div>
    </footer>

    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/js/bootstrap.bundle.min.js"></script>
    <script>
        // Auto-refresh every 30 seconds
        setTimeout(() => location.reload(), 30000);
    </script>
</body>
</html>
"""

@app.route('/')
def dashboard():
    """User dashboard - simple view for vehicle owners"""
    try:
        vehicle_id = "DEMO_VEHICLE_001"
        
        # Get data
        stats = firebase_client.get_statistics()
        recent_data = firebase_client.get_latest_sensor_data(vehicle_id, 5)
        alerts = firebase_client.get_active_alerts(vehicle_id)
        
        # Calculate simple health score
        health_score = 85  # Mock health score
        if alerts:
            critical_alerts = [a for a in alerts if a.get('severity') in ['high', 'critical']]
            if critical_alerts:
                health_score = max(40, health_score - len(critical_alerts) * 20)
            else:
                health_score = max(60, health_score - len(alerts) * 10)
        
        return render_template_string(USER_DASHBOARD_TEMPLATE,
                                    stats=stats,
                                    recent_data=recent_data,
                                    alerts=alerts,
                                    health_score=health_score,
                                    current_time=datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
    except Exception as e:
        logger.error(f"Error in user dashboard: {e}")
        return f"<h1>Error</h1><p>{str(e)}</p>"

@app.route('/generate-data')
def generate_data():
    """Generate test sensor data"""
    try:
        vehicle_id = "DEMO_VEHICLE_001"
        
        # Generate data with 20% chance of anomaly
        include_anomaly = request.args.get('anomaly', 'false').lower() == 'true'
        
        simulated_data = sensor_simulator.generate_data(include_anomaly)
        simulated_data['vehicle_id'] = vehicle_id
        
        # Store data
        firebase_client.store_sensor_data(simulated_data)
        
        # Check for anomalies
        anomaly_result = anomaly_detector.detect_anomaly(simulated_data)
        
        return jsonify({
            'status': 'success',
            'message': 'Test data generated successfully',
            'data': simulated_data,
            'anomaly_detected': anomaly_result.get('is_anomaly', False),
            'redirect': '/'
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/maintenance-tips')
def maintenance_tips():
    """Show maintenance tips"""
    tips_html = """
    <div class="container mt-4">
        <h2><i class="fas fa-lightbulb"></i> Vehicle Maintenance Tips</h2>
        <div class="row">
            <div class="col-md-6">
                <div class="card">
                    <div class="card-header"><h5>Regular Checks</h5></div>
                    <div class="card-body">
                        <ul>
                            <li>Check oil level monthly</li>
                            <li>Monitor tire pressure</li>
                            <li>Test battery voltage</li>
                            <li>Check coolant levels</li>
                        </ul>
                    </div>
                </div>
            </div>
            <div class="col-md-6">
                <div class="card">
                    <div class="card-header"><h5>Warning Signs</h5></div>
                    <div class="card-body">
                        <ul>
                            <li>Engine overheating</li>
                            <li>Low battery voltage</li>
                            <li>Unusual engine sounds</li>
                            <li>Poor fuel efficiency</li>
                        </ul>
                    </div>
                </div>
            </div>
        </div>
        <a href="/" class="btn btn-primary mt-3">Back to Dashboard</a>
    </div>
    """
    return tips_html

@app.route('/appointments')
def appointments():
    """View user's appointments"""
    appointments_html = """
    <div class="container mt-4">
        <h2><i class="fas fa-calendar-alt"></i> My Appointments</h2>
        <div class="alert alert-info">
            <h5><i class="fas fa-info-circle"></i> Automatic Scheduling</h5>
            <p>When our system detects potential issues with your vehicle, we automatically schedule service appointments for you. You'll receive notifications via email and SMS.</p>
        </div>

        <div class="card">
            <div class="card-header">
                <h5>Upcoming Appointments</h5>
            </div>
            <div class="card-body">
                <div class="text-center py-4">
                    <i class="fas fa-calendar-check fa-3x text-success mb-3"></i>
                    <h5>No Upcoming Appointments</h5>
                    <p class="text-muted">Your vehicle is running smoothly! We'll automatically schedule service when needed.</p>
                </div>
            </div>
        </div>

        <div class="card mt-3">
            <div class="card-header">
                <h5>How It Works</h5>
            </div>
            <div class="card-body">
                <div class="row">
                    <div class="col-md-4 text-center">
                        <i class="fas fa-search fa-2x text-primary mb-2"></i>
                        <h6>1. Detection</h6>
                        <p><small>Our AI monitors your vehicle 24/7</small></p>
                    </div>
                    <div class="col-md-4 text-center">
                        <i class="fas fa-calendar-plus fa-2x text-warning mb-2"></i>
                        <h6>2. Auto-Schedule</h6>
                        <p><small>We automatically book service appointments</small></p>
                    </div>
                    <div class="col-md-4 text-center">
                        <i class="fas fa-bell fa-2x text-success mb-2"></i>
                        <h6>3. Notification</h6>
                        <p><small>You receive instant alerts and reminders</small></p>
                    </div>
                </div>
            </div>
        </div>

        <a href="/" class="btn btn-primary mt-3">Back to Dashboard</a>
    </div>
    """
    return appointments_html

@app.route('/contact-service')
def contact_service():
    """Contact service center"""
    contact_html = """
    <div class="container mt-4">
        <h2><i class="fas fa-phone"></i> Contact Service Center</h2>
        <div class="alert alert-info">
            <h5>Emergency Service</h5>
            <p><strong>Phone:</strong> 1-800-VEHICLE</p>
            <p><strong>Email:</strong> service@vehiclemonitor.com</p>
            <p><strong>Hours:</strong> 24/7 Emergency Support</p>
        </div>

        <div class="card mt-3">
            <div class="card-header">
                <h5>Automatic Service Scheduling</h5>
            </div>
            <div class="card-body">
                <p>Our smart system automatically schedules service appointments when issues are detected. You'll receive:</p>
                <ul>
                    <li>SMS notifications for urgent issues</li>
                    <li>Email confirmations for scheduled appointments</li>
                    <li>Reminder calls 24 hours before service</li>
                    <li>Real-time updates on service progress</li>
                </ul>
            </div>
        </div>

        <a href="/" class="btn btn-primary mt-3">Back to Dashboard</a>
    </div>
    """
    return contact_html

if __name__ == '__main__':
    print("🚗 Starting User/Driver Application...")
    print("📱 Access at: http://localhost:5001")
    print("👤 This is the simplified interface for vehicle owners")
    app.run(host='0.0.0.0', port=5001, debug=True)
