"""
Service Center Application for Vehicle Engine Health Monitoring
Advanced interface for service technicians and fleet managers
"""
from flask import Flask, jsonify, request, render_template_string
from datetime import datetime, timedelta
import sys
import os
import uuid

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from database.firebase_client import firebase_client
from ml_models.anomaly_detector import AnomalyDetector
from sensors.sensor_simulator import SensorSimulator
from utils.logger import setup_logger

logger = setup_logger(__name__)

app = Flask(__name__)
app.config['SECRET_KEY'] = 'service-app-secret-key'

# Initialize components
anomaly_detector = AnomalyDetector()
sensor_simulator = SensorSimulator()

# Appointment Management System
class AppointmentManager:
    def __init__(self):
        self.appointments = {}  # In-memory storage for demo
        self.service_slots = self._generate_service_slots()

    def _generate_service_slots(self):
        """Generate available service slots for the next 30 days"""
        slots = []
        start_date = datetime.now().replace(hour=9, minute=0, second=0, microsecond=0)

        for day in range(30):
            current_date = start_date + timedelta(days=day)
            # Skip weekends
            if current_date.weekday() < 5:  # Monday = 0, Friday = 4
                # Generate slots from 9 AM to 5 PM, every 2 hours
                for hour in range(9, 17, 2):
                    slot_time = current_date.replace(hour=hour)
                    slots.append({
                        'datetime': slot_time,
                        'available': True,
                        'service_type': 'general'
                    })
        return slots

    def schedule_automatic_appointment(self, vehicle_id, alert_data, urgency='medium'):
        """Automatically schedule an appointment based on alert severity"""
        try:
            # Determine appointment urgency based on alert severity
            if alert_data.get('severity') in ['critical', 'high']:
                urgency = 'urgent'
                days_ahead = 1  # Next business day
            elif alert_data.get('severity') == 'medium':
                urgency = 'medium'
                days_ahead = 7  # Within a week
            else:
                urgency = 'low'
                days_ahead = 14  # Within two weeks

            # Find next available slot
            target_date = datetime.now() + timedelta(days=days_ahead)
            available_slot = None

            for slot in self.service_slots:
                if (slot['available'] and
                    slot['datetime'] >= target_date and
                    slot['datetime'] <= target_date + timedelta(days=7)):
                    available_slot = slot
                    break

            if not available_slot:
                # If no slot found, use the earliest available
                for slot in self.service_slots:
                    if slot['available']:
                        available_slot = slot
                        break

            if available_slot:
                appointment_id = str(uuid.uuid4())[:8]
                appointment = {
                    'appointment_id': appointment_id,
                    'vehicle_id': vehicle_id,
                    'scheduled_datetime': available_slot['datetime'].isoformat(),
                    'urgency': urgency,
                    'status': 'scheduled',
                    'service_type': self._determine_service_type(alert_data),
                    'estimated_duration': self._estimate_duration(alert_data),
                    'alert_reference': alert_data.get('alert_id'),
                    'reason': alert_data.get('message', 'Preventive maintenance'),
                    'created_at': datetime.now().isoformat(),
                    'auto_scheduled': True
                }

                # Mark slot as unavailable
                available_slot['available'] = False

                # Store appointment
                self.appointments[appointment_id] = appointment

                logger.info(f"Auto-scheduled appointment {appointment_id} for vehicle {vehicle_id}")
                return appointment
            else:
                logger.warning(f"No available slots for vehicle {vehicle_id}")
                return None

        except Exception as e:
            logger.error(f"Error scheduling appointment: {e}")
            return None

    def _determine_service_type(self, alert_data):
        """Determine service type based on alert"""
        alert_type = alert_data.get('alert_type', '').lower()

        service_mapping = {
            'battery_failure': 'Battery Service',
            'fuel_leak': 'Fuel System Repair',
            'oil_degradation': 'Oil Change & Filter',
            'coolant_leak': 'Cooling System Service',
            'overheating': 'Engine Diagnostics',
            'maintenance_due': 'Scheduled Maintenance'
        }

        return service_mapping.get(alert_type, 'General Inspection')

    def _estimate_duration(self, alert_data):
        """Estimate service duration based on alert type"""
        alert_type = alert_data.get('alert_type', '').lower()

        duration_mapping = {
            'battery_failure': '1 hour',
            'fuel_leak': '3-4 hours',
            'oil_degradation': '30 minutes',
            'coolant_leak': '2-3 hours',
            'overheating': '2-4 hours',
            'maintenance_due': '1-2 hours'
        }

        return duration_mapping.get(alert_type, '1-2 hours')

    def get_appointments(self, vehicle_id=None):
        """Get appointments, optionally filtered by vehicle"""
        if vehicle_id:
            return [apt for apt in self.appointments.values() if apt['vehicle_id'] == vehicle_id]
        return list(self.appointments.values())

    def get_appointment(self, appointment_id):
        """Get specific appointment"""
        return self.appointments.get(appointment_id)

    def update_appointment_status(self, appointment_id, status):
        """Update appointment status"""
        if appointment_id in self.appointments:
            self.appointments[appointment_id]['status'] = status
            self.appointments[appointment_id]['updated_at'] = datetime.now().isoformat()
            return True
        return False

# Global appointment manager
appointment_manager = AppointmentManager()

# Service Dashboard Template
SERVICE_DASHBOARD_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Service Center Dashboard - Vehicle Monitoring</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
    <style>
        .metric-card { border-left: 4px solid #007bff; }
        .alert-critical { border-left: 4px solid #dc3545; }
        .alert-high { border-left: 4px solid #fd7e14; }
        .alert-medium { border-left: 4px solid #ffc107; }
        .vehicle-status { font-size: 0.9rem; }
        .data-table { font-size: 0.85rem; }
    </style>
</head>
<body>
    <nav class="navbar navbar-expand-lg navbar-dark bg-dark">
        <div class="container-fluid">
            <a class="navbar-brand" href="/">
                <i class="fas fa-tools"></i> Service Center Dashboard
            </a>
            <ul class="navbar-nav ms-auto">
                <li class="nav-item">
                    <a class="nav-link" href="/analytics">
                        <i class="fas fa-chart-bar"></i> Analytics
                    </a>
                </li>
                <li class="nav-item">
                    <a class="nav-link" href="/appointments">
                        <i class="fas fa-calendar-alt"></i> Appointments
                    </a>
                </li>
                <li class="nav-item">
                    <a class="nav-link" href="/fleet-overview">
                        <i class="fas fa-cars"></i> Fleet Overview
                    </a>
                </li>
                <li class="nav-item">
                    <a class="nav-link" href="/simulation">
                        <i class="fas fa-flask"></i> Test Simulation
                    </a>
                </li>
            </ul>
        </div>
    </nav>

    <div class="container-fluid mt-3">
        <div class="row">
            <div class="col-12">
                <h2><i class="fas fa-tachometer-alt"></i> Service Center Monitoring Dashboard</h2>
                <p class="text-muted">Advanced vehicle health monitoring and diagnostics</p>
            </div>
        </div>

        <!-- Key Metrics -->
        <div class="row mb-4">
            <div class="col-md-3">
                <div class="card metric-card">
                    <div class="card-body">
                        <div class="d-flex justify-content-between">
                            <div>
                                <h4 class="text-primary">{{ stats.total_vehicles }}</h4>
                                <p class="mb-0">Monitored Vehicles</p>
                            </div>
                            <i class="fas fa-car fa-2x text-primary"></i>
                        </div>
                    </div>
                </div>
            </div>
            <div class="col-md-3">
                <div class="card metric-card">
                    <div class="card-body">
                        <div class="d-flex justify-content-between">
                            <div>
                                <h4 class="text-warning">{{ critical_alerts }}</h4>
                                <p class="mb-0">Critical Alerts</p>
                            </div>
                            <i class="fas fa-exclamation-triangle fa-2x text-warning"></i>
                        </div>
                    </div>
                </div>
            </div>
            <div class="col-md-3">
                <div class="card metric-card">
                    <div class="card-body">
                        <div class="d-flex justify-content-between">
                            <div>
                                <h4 class="text-success">{{ stats.total_sensor_records }}</h4>
                                <p class="mb-0">Data Points</p>
                            </div>
                            <i class="fas fa-database fa-2x text-success"></i>
                        </div>
                    </div>
                </div>
            </div>
            <div class="col-md-3">
                <div class="card metric-card">
                    <div class="card-body">
                        <div class="d-flex justify-content-between">
                            <div>
                                <h4 class="text-info">{{ ml_accuracy }}%</h4>
                                <p class="mb-0">ML Accuracy</p>
                            </div>
                            <i class="fas fa-brain fa-2x text-info"></i>
                        </div>
                    </div>
                </div>
            </div>
        </div>

        <div class="row">
            <!-- Vehicle Details -->
            <div class="col-md-8">
                <div class="card">
                    <div class="card-header">
                        <h5><i class="fas fa-car-side"></i> Vehicle: DEMO_VEHICLE_001 - Detailed Analysis</h5>
                    </div>
                    <div class="card-body">
                        {% if recent_data %}
                        <div class="row mb-3">
                            {% set latest = recent_data[0] %}
                            <div class="col-md-2">
                                <div class="text-center">
                                    <div class="h5 text-{{ 'success' if latest.sensors.voltage >= 12.0 else 'warning' if latest.sensors.voltage >= 11.5 else 'danger' }}">
                                        {{ "%.1f"|format(latest.sensors.voltage) }}V
                                    </div>
                                    <small>Battery</small>
                                </div>
                            </div>
                            <div class="col-md-2">
                                <div class="text-center">
                                    <div class="h5 text-{{ 'success' if latest.sensors.fuel_level >= 25 else 'warning' if latest.sensors.fuel_level >= 10 else 'danger' }}">
                                        {{ "%.0f"|format(latest.sensors.fuel_level) }}%
                                    </div>
                                    <small>Fuel</small>
                                </div>
                            </div>
                            <div class="col-md-2">
                                <div class="text-center">
                                    <div class="h5 text-{{ 'success' if latest.sensors.oil_quality >= 50 else 'warning' if latest.sensors.oil_quality >= 25 else 'danger' }}">
                                        {{ "%.0f"|format(latest.sensors.oil_quality) }}%
                                    </div>
                                    <small>Oil Quality</small>
                                </div>
                            </div>
                            <div class="col-md-2">
                                <div class="text-center">
                                    <div class="h5 text-{{ 'success' if latest.sensors.water_level >= 50 else 'warning' if latest.sensors.water_level >= 25 else 'danger' }}">
                                        {{ "%.0f"|format(latest.sensors.water_level) }}%
                                    </div>
                                    <small>Coolant</small>
                                </div>
                            </div>
                            <div class="col-md-2">
                                <div class="text-center">
                                    <div class="h5 text-primary">
                                        {{ "%.0f"|format(latest.sensors.speed) }}
                                    </div>
                                    <small>Speed (km/h)</small>
                                </div>
                            </div>
                            <div class="col-md-2">
                                <div class="text-center">
                                    <div class="h5 text-{{ 'success' if latest.sensors.temperature <= 100 else 'warning' if latest.sensors.temperature <= 110 else 'danger' }}">
                                        {{ "%.0f"|format(latest.sensors.temperature) }}°C
                                    </div>
                                    <small>Engine Temp</small>
                                </div>
                            </div>
                        </div>
                        
                        <h6>Recent Sensor Data</h6>
                        <div class="table-responsive">
                            <table class="table table-sm data-table">
                                <thead>
                                    <tr>
                                        <th>Time</th>
                                        <th>Voltage</th>
                                        <th>Fuel</th>
                                        <th>Oil</th>
                                        <th>Coolant</th>
                                        <th>Speed</th>
                                        <th>Temp</th>
                                        <th>Status</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {% for record in recent_data[:10] %}
                                    <tr>
                                        <td><small>{{ record.timestamp[-8:-3] }}</small></td>
                                        <td>{{ "%.1f"|format(record.sensors.voltage) }}V</td>
                                        <td>{{ "%.0f"|format(record.sensors.fuel_level) }}%</td>
                                        <td>{{ "%.0f"|format(record.sensors.oil_quality) }}%</td>
                                        <td>{{ "%.0f"|format(record.sensors.water_level) }}%</td>
                                        <td>{{ "%.0f"|format(record.sensors.speed) }}</td>
                                        <td>{{ "%.0f"|format(record.sensors.temperature) }}°C</td>
                                        <td>
                                            <span class="badge bg-success">Normal</span>
                                        </td>
                                    </tr>
                                    {% endfor %}
                                </tbody>
                            </table>
                        </div>
                        {% else %}
                        <div class="alert alert-info">
                            <i class="fas fa-info-circle"></i> No sensor data available. 
                            <a href="/simulation" class="btn btn-sm btn-primary">Generate Test Data</a>
                        </div>
                        {% endif %}
                    </div>
                </div>
            </div>

            <!-- Alerts and Actions -->
            <div class="col-md-4">
                <div class="card mb-3">
                    <div class="card-header">
                        <h5><i class="fas fa-bell"></i> Active Alerts</h5>
                    </div>
                    <div class="card-body" style="max-height: 300px; overflow-y: auto;">
                        {% if alerts %}
                            {% for alert in alerts %}
                            <div class="alert alert-{{ alert.severity }} p-2 mb-2">
                                <div class="d-flex justify-content-between align-items-start">
                                    <div>
                                        <strong>{{ alert.alert_type|title }}</strong>
                                        <br><small>{{ alert.message }}</small>
                                        <br><small class="text-muted">{{ alert.created_at[-8:-3] }}</small>
                                    </div>
                                    <span class="badge bg-{{ 'danger' if alert.severity in ['high', 'critical'] else 'warning' }}">
                                        {{ alert.severity|title }}
                                    </span>
                                </div>
                            </div>
                            {% endfor %}
                        {% else %}
                            <div class="alert alert-success">
                                <i class="fas fa-check-circle"></i> No active alerts
                            </div>
                        {% endif %}
                    </div>
                </div>

                <div class="card">
                    <div class="card-header">
                        <h5><i class="fas fa-tools"></i> Service Actions</h5>
                    </div>
                    <div class="card-body">
                        <div class="d-grid gap-2">
                            <button class="btn btn-primary btn-sm" onclick="generateData(false)">
                                <i class="fas fa-play"></i> Generate Normal Data
                            </button>
                            <button class="btn btn-warning btn-sm" onclick="generateData(true)">
                                <i class="fas fa-exclamation-triangle"></i> Simulate Anomaly
                            </button>
                            <button class="btn btn-success btn-sm" onclick="scheduleAppointment()">
                                <i class="fas fa-calendar-plus"></i> Auto Schedule Service
                            </button>
                            <a href="/appointments" class="btn btn-info btn-sm">
                                <i class="fas fa-calendar-alt"></i> View Appointments
                            </a>
                            <a href="/analytics" class="btn btn-secondary btn-sm">
                                <i class="fas fa-chart-line"></i> Analytics
                            </a>
                        </div>
                    </div>
                </div>

                <div class="card mt-3">
                    <div class="card-header">
                        <h5><i class="fas fa-calendar-check"></i> Upcoming Appointments</h5>
                    </div>
                    <div class="card-body">
                        {% set vehicle_appointments = appointments[:3] %}
                        {% if vehicle_appointments %}
                            {% for apt in vehicle_appointments %}
                            <div class="alert alert-info p-2 mb-2">
                                <div class="d-flex justify-content-between align-items-start">
                                    <div>
                                        <strong>{{ apt.service_type }}</strong>
                                        <br><small>{{ apt.scheduled_datetime[:16] }}</small>
                                        <br><small class="text-muted">{{ apt.reason }}</small>
                                    </div>
                                    <span class="badge bg-{{ 'warning' if apt.urgency == 'urgent' else 'info' if apt.urgency == 'medium' else 'secondary' }}">
                                        {{ apt.urgency|title }}
                                    </span>
                                </div>
                            </div>
                            {% endfor %}
                            <a href="/appointments" class="btn btn-sm btn-outline-primary">View All Appointments</a>
                        {% else %}
                            <div class="text-center text-muted">
                                <i class="fas fa-calendar fa-2x mb-2"></i>
                                <p class="mb-0">No upcoming appointments</p>
                            </div>
                        {% endif %}
                    </div>
                </div>
            </div>
        </div>
    </div>

    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/js/bootstrap.bundle.min.js"></script>
    <script>
        function generateData(includeAnomaly) {
            fetch('/generate-data?anomaly=' + includeAnomaly, {method: 'POST'})
                .then(response => response.json())
                .then(data => {
                    if (data.status === 'success') {
                        location.reload();
                    }
                });
        }

        function scheduleAppointment() {
            fetch('/schedule-appointment/DEMO_VEHICLE_001', {method: 'POST'})
                .then(response => response.json())
                .then(data => {
                    if (data.status === 'success') {
                        alert('Appointment scheduled successfully!\\n' +
                              'Service: ' + data.appointment.service_type + '\\n' +
                              'Date: ' + data.appointment.scheduled_datetime.substring(0, 16) + '\\n' +
                              'Urgency: ' + data.appointment.urgency);
                        location.reload();
                    } else {
                        alert('Error scheduling appointment: ' + data.message);
                    }
                })
                .catch(error => {
                    alert('Error scheduling appointment: ' + error.message);
                });
        }

        // Auto-refresh every 15 seconds
        setTimeout(() => location.reload(), 15000);
    </script>
</body>
</html>
"""

@app.route('/')
def dashboard():
    """Service center dashboard - advanced view for technicians"""
    try:
        vehicle_id = "DEMO_VEHICLE_001"

        # Get data
        stats = firebase_client.get_statistics()
        recent_data = firebase_client.get_latest_sensor_data(vehicle_id, 20)
        alerts = firebase_client.get_active_alerts(vehicle_id)
        appointments = appointment_manager.get_appointments(vehicle_id)

        # Calculate metrics
        critical_alerts = len([a for a in alerts if a.get('severity') in ['high', 'critical']])
        ml_accuracy = 99  # Mock ML accuracy

        return render_template_string(SERVICE_DASHBOARD_TEMPLATE,
                                    stats=stats,
                                    recent_data=recent_data,
                                    alerts=alerts,
                                    appointments=appointments,
                                    critical_alerts=critical_alerts,
                                    ml_accuracy=ml_accuracy,
                                    current_time=datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
    except Exception as e:
        logger.error(f"Error in service dashboard: {e}")
        return f"<h1>Service Dashboard Error</h1><p>{str(e)}</p>"

@app.route('/generate-data', methods=['POST'])
def generate_data():
    """Generate test sensor data for service testing"""
    try:
        vehicle_id = "DEMO_VEHICLE_001"
        include_anomaly = request.args.get('anomaly', 'false').lower() == 'true'

        simulated_data = sensor_simulator.generate_data(include_anomaly)
        simulated_data['vehicle_id'] = vehicle_id

        # Store data
        firebase_client.store_sensor_data(simulated_data)

        # Check for anomalies
        anomaly_result = anomaly_detector.detect_anomaly(simulated_data)

        # If anomaly detected, automatically schedule appointment
        if anomaly_result.get('is_anomaly', False):
            alert_data = {
                'alert_id': f"alert_{len(firebase_client.data_store.get('alerts', []))}",
                'vehicle_id': vehicle_id,
                'alert_type': anomaly_result.get('anomaly_type', 'unknown'),
                'severity': 'high' if anomaly_result.get('confidence', 0) > 0.8 else 'medium',
                'message': f"Anomaly detected: {anomaly_result.get('anomaly_type', 'unknown')}"
            }

            # Auto-schedule appointment
            appointment = appointment_manager.schedule_automatic_appointment(vehicle_id, alert_data)

            return jsonify({
                'status': 'success',
                'message': f'Test data generated with anomaly - Appointment auto-scheduled',
                'anomaly_detected': True,
                'anomaly_type': anomaly_result.get('anomaly_type'),
                'confidence': anomaly_result.get('confidence', 0),
                'appointment_scheduled': appointment is not None,
                'appointment_id': appointment.get('appointment_id') if appointment else None
            })

        return jsonify({
            'status': 'success',
            'message': f'Test data generated normally',
            'anomaly_detected': False,
            'appointment_scheduled': False
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/schedule-appointment/<vehicle_id>', methods=['POST'])
def schedule_appointment(vehicle_id):
    """Manually schedule an appointment for a vehicle"""
    try:
        # Get the most recent alert for this vehicle
        alerts = firebase_client.get_active_alerts(vehicle_id)

        if alerts:
            # Use the most recent alert
            alert_data = alerts[0]
        else:
            # Create a general maintenance alert
            alert_data = {
                'alert_id': f"manual_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                'vehicle_id': vehicle_id,
                'alert_type': 'maintenance_due',
                'severity': 'medium',
                'message': 'Scheduled maintenance requested'
            }

        appointment = appointment_manager.schedule_automatic_appointment(vehicle_id, alert_data)

        if appointment:
            return jsonify({
                'status': 'success',
                'message': 'Appointment scheduled successfully',
                'appointment': appointment
            })
        else:
            return jsonify({
                'status': 'error',
                'message': 'No available appointment slots'
            }), 400

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/appointments')
def appointments():
    """Appointments management page"""
    try:
        all_appointments = appointment_manager.get_appointments()
        # Sort by scheduled datetime
        all_appointments.sort(key=lambda x: x['scheduled_datetime'])

        appointments_html = f"""
        <div class="container-fluid mt-3">
            <h2><i class="fas fa-calendar-alt"></i> Appointment Management</h2>

            <div class="row mb-3">
                <div class="col-md-4">
                    <div class="card">
                        <div class="card-body text-center">
                            <h4 class="text-primary">{len(all_appointments)}</h4>
                            <p class="mb-0">Total Appointments</p>
                        </div>
                    </div>
                </div>
                <div class="col-md-4">
                    <div class="card">
                        <div class="card-body text-center">
                            <h4 class="text-warning">{len([a for a in all_appointments if a['urgency'] == 'urgent'])}</h4>
                            <p class="mb-0">Urgent Appointments</p>
                        </div>
                    </div>
                </div>
                <div class="col-md-4">
                    <div class="card">
                        <div class="card-body text-center">
                            <h4 class="text-success">{len([a for a in all_appointments if a['status'] == 'scheduled'])}</h4>
                            <p class="mb-0">Scheduled</p>
                        </div>
                    </div>
                </div>
            </div>

            <div class="card">
                <div class="card-header d-flex justify-content-between">
                    <h5><i class="fas fa-list"></i> All Appointments</h5>
                    <button class="btn btn-primary btn-sm" onclick="scheduleNewAppointment()">
                        <i class="fas fa-plus"></i> Schedule New
                    </button>
                </div>
                <div class="card-body">
                    {'<div class="table-responsive">' if all_appointments else ''}
                    {'<table class="table table-hover">' if all_appointments else ''}
                    {'<thead><tr><th>ID</th><th>Vehicle</th><th>Service Type</th><th>Date & Time</th><th>Urgency</th><th>Status</th><th>Duration</th><th>Actions</th></tr></thead>' if all_appointments else ''}
                    {'<tbody>' if all_appointments else ''}
        """

        if all_appointments:
            for apt in all_appointments:
                urgency_color = {'urgent': 'danger', 'medium': 'warning', 'low': 'secondary'}.get(apt['urgency'], 'secondary')
                status_color = {'scheduled': 'primary', 'completed': 'success', 'cancelled': 'danger'}.get(apt['status'], 'secondary')

                appointments_html += f"""
                            <tr>
                                <td><small>{apt['appointment_id']}</small></td>
                                <td>{apt['vehicle_id']}</td>
                                <td>{apt['service_type']}</td>
                                <td>{apt['scheduled_datetime'][:16]}</td>
                                <td><span class="badge bg-{urgency_color}">{apt['urgency'].title()}</span></td>
                                <td><span class="badge bg-{status_color}">{apt['status'].title()}</span></td>
                                <td>{apt['estimated_duration']}</td>
                                <td>
                                    <button class="btn btn-sm btn-outline-primary" onclick="viewAppointment('{apt['appointment_id']}')">
                                        <i class="fas fa-eye"></i>
                                    </button>
                                    <button class="btn btn-sm btn-outline-success" onclick="completeAppointment('{apt['appointment_id']}')">
                                        <i class="fas fa-check"></i>
                                    </button>
                                </td>
                            </tr>
                """

            appointments_html += """
                        </tbody>
                    </table>
                </div>
            """
        else:
            appointments_html += """
                    <div class="text-center py-4">
                        <i class="fas fa-calendar fa-3x text-muted mb-3"></i>
                        <h5>No Appointments Scheduled</h5>
                        <p class="text-muted">Schedule appointments automatically when anomalies are detected</p>
                        <button class="btn btn-primary" onclick="scheduleNewAppointment()">
                            <i class="fas fa-plus"></i> Schedule First Appointment
                        </button>
                    </div>
            """

        appointments_html += """
                </div>
            </div>

            <a href="/" class="btn btn-secondary mt-3">Back to Dashboard</a>
        </div>

        <script>
            function scheduleNewAppointment() {
                fetch('/schedule-appointment/DEMO_VEHICLE_001', {method: 'POST'})
                    .then(response => response.json())
                    .then(data => {
                        if (data.status === 'success') {
                            alert('New appointment scheduled successfully!');
                            location.reload();
                        } else {
                            alert('Error: ' + data.message);
                        }
                    });
            }

            function viewAppointment(appointmentId) {
                alert('Viewing appointment: ' + appointmentId + '\\nThis would open a detailed view in a real application.');
            }

            function completeAppointment(appointmentId) {
                if (confirm('Mark this appointment as completed?')) {
                    fetch('/appointment/' + appointmentId + '/complete', {method: 'POST'})
                        .then(response => response.json())
                        .then(data => {
                            if (data.status === 'success') {
                                alert('Appointment marked as completed!');
                                location.reload();
                            }
                        });
                }
            }
        </script>
        """

        return appointments_html

    except Exception as e:
        return f"<h1>Error</h1><p>{str(e)}</p>"

@app.route('/appointment/<appointment_id>/complete', methods=['POST'])
def complete_appointment(appointment_id):
    """Mark an appointment as completed"""
    try:
        success = appointment_manager.update_appointment_status(appointment_id, 'completed')
        if success:
            return jsonify({'status': 'success', 'message': 'Appointment completed'})
        else:
            return jsonify({'status': 'error', 'message': 'Appointment not found'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/analytics')
def analytics():
    """Advanced analytics page"""
    analytics_html = """
    <div class="container-fluid mt-3">
        <h2><i class="fas fa-chart-bar"></i> Advanced Analytics</h2>
        <div class="row">
            <div class="col-md-6">
                <div class="card">
                    <div class="card-header"><h5>Predictive Maintenance</h5></div>
                    <div class="card-body">
                        <p><strong>Next Service Due:</strong> 2,500 km</p>
                        <p><strong>Oil Change:</strong> 1,200 km</p>
                        <p><strong>Battery Health:</strong> 85%</p>
                        <p><strong>Predicted Issues:</strong> None detected</p>
                    </div>
                </div>
            </div>
            <div class="col-md-6">
                <div class="card">
                    <div class="card-header"><h5>ML Model Performance</h5></div>
                    <div class="card-body">
                        <p><strong>Accuracy:</strong> 99.2%</p>
                        <p><strong>False Positives:</strong> 0.8%</p>
                        <p><strong>Detection Rate:</strong> 98.5%</p>
                        <p><strong>Last Training:</strong> 2 hours ago</p>
                    </div>
                </div>
            </div>
        </div>
        <a href="/" class="btn btn-primary mt-3">Back to Dashboard</a>
    </div>
    """
    return analytics_html

@app.route('/fleet-overview')
def fleet_overview():
    """Fleet management overview"""
    fleet_html = """
    <div class="container-fluid mt-3">
        <h2><i class="fas fa-cars"></i> Fleet Overview</h2>
        <div class="table-responsive">
            <table class="table table-striped">
                <thead>
                    <tr>
                        <th>Vehicle ID</th>
                        <th>Status</th>
                        <th>Health Score</th>
                        <th>Last Update</th>
                        <th>Active Alerts</th>
                        <th>Actions</th>
                    </tr>
                </thead>
                <tbody>
                    <tr>
                        <td>DEMO_VEHICLE_001</td>
                        <td><span class="badge bg-success">Online</span></td>
                        <td>85%</td>
                        <td>Just now</td>
                        <td>2</td>
                        <td>
                            <button class="btn btn-sm btn-primary">View Details</button>
                        </td>
                    </tr>
                    <tr>
                        <td>DEMO_VEHICLE_002</td>
                        <td><span class="badge bg-secondary">Offline</span></td>
                        <td>92%</td>
                        <td>2 hours ago</td>
                        <td>0</td>
                        <td>
                            <button class="btn btn-sm btn-outline-primary">View Details</button>
                        </td>
                    </tr>
                </tbody>
            </table>
        </div>
        <a href="/" class="btn btn-primary mt-3">Back to Dashboard</a>
    </div>
    """
    return fleet_html

@app.route('/simulation')
def simulation():
    """Advanced simulation controls"""
    simulation_html = """
    <div class="container-fluid mt-3">
        <h2><i class="fas fa-flask"></i> Advanced Simulation</h2>
        <div class="row">
            <div class="col-md-6">
                <div class="card">
                    <div class="card-header"><h5>Simulation Controls</h5></div>
                    <div class="card-body">
                        <div class="d-grid gap-2">
                            <button class="btn btn-success" onclick="generateData(false)">Generate Normal Data</button>
                            <button class="btn btn-warning" onclick="generateData(true)">Simulate Battery Failure</button>
                            <button class="btn btn-danger" onclick="generateData(true)">Simulate Overheating</button>
                            <button class="btn btn-info" onclick="generateData(true)">Simulate Fuel Leak</button>
                        </div>
                    </div>
                </div>
            </div>
            <div class="col-md-6">
                <div class="card">
                    <div class="card-header"><h5>Simulation Results</h5></div>
                    <div class="card-body" id="results">
                        <p>Click a simulation button to see results</p>
                    </div>
                </div>
            </div>
        </div>
        <a href="/" class="btn btn-primary mt-3">Back to Dashboard</a>
    </div>
    <script>
        function generateData(includeAnomaly) {
            fetch('/generate-data?anomaly=' + includeAnomaly, {method: 'POST'})
                .then(response => response.json())
                .then(data => {
                    document.getElementById('results').innerHTML = 
                        '<div class="alert alert-' + (data.anomaly_detected ? 'warning' : 'success') + '">' +
                        '<strong>Result:</strong> ' + data.message + '<br>' +
                        '<strong>Anomaly Detected:</strong> ' + (data.anomaly_detected ? 'Yes' : 'No') + '<br>' +
                        (data.anomaly_type ? '<strong>Type:</strong> ' + data.anomaly_type + '<br>' : '') +
                        (data.confidence ? '<strong>Confidence:</strong> ' + (data.confidence * 100).toFixed(1) + '%' : '') +
                        '</div>';
                });
        }
    </script>
    """
    return simulation_html

if __name__ == '__main__':
    print("🔧 Starting Service Center Application...")
    print("🏢 Access at: http://localhost:5002")
    print("👨‍🔧 This is the advanced interface for service technicians")
    app.run(host='0.0.0.0', port=5002, debug=True)
