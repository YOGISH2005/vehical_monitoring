"""
REST API routes for Vehicle Monitoring System
"""
from flask import Blueprint, request, jsonify
from datetime import datetime
from typing import Dict, Any
from src.database.firebase_client import firebase_client
from src.ml_models.anomaly_detector import AnomalyDetector
from src.sensors.sensor_simulator import SensorSimulator
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

def create_api_routes() -> Blueprint:
    """Create and configure API routes"""
    
    api = Blueprint('api', __name__)
    anomaly_detector = AnomalyDetector()
    sensor_simulator = SensorSimulator()
    
    @api.route('/health', methods=['GET'])
    def health_check():
        """API health check endpoint"""
        return jsonify({
            'status': 'healthy',
            'timestamp': datetime.now().isoformat(),
            'service': 'Vehicle Monitoring API'
        })
    
    @api.route('/sensor-data', methods=['POST'])
    def receive_sensor_data():
        """
        Receive sensor data from IoT devices
        Expected JSON format:
        {
            "vehicle_id": "string",
            "timestamp": "ISO datetime",
            "sensors": {
                "voltage": float,
                "fuel_level": float,
                "oil_quality": float,
                "water_level": float,
                "speed": float,
                "temperature": float
            }
        }
        """
        try:
            data = request.get_json()
            
            if not data:
                return jsonify({'error': 'No data provided'}), 400
            
            # Validate required fields
            required_fields = ['vehicle_id', 'sensors']
            for field in required_fields:
                if field not in data:
                    return jsonify({'error': f'Missing required field: {field}'}), 400
            
            # Add timestamp if not provided
            if 'timestamp' not in data:
                data['timestamp'] = datetime.now().isoformat()
            
            # Store sensor data
            success = firebase_client.store_sensor_data(data)
            
            if not success:
                return jsonify({'error': 'Failed to store sensor data'}), 500
            
            # Perform anomaly detection
            anomaly_result = anomaly_detector.detect_anomaly(data)
            
            response = {
                'status': 'success',
                'message': 'Sensor data received and processed',
                'anomaly_detection': anomaly_result,
                'timestamp': datetime.now().isoformat()
            }
            
            return jsonify(response), 200
            
        except Exception as e:
            logger.error(f"Error processing sensor data: {e}")
            return jsonify({'error': 'Internal server error'}), 500
    
    @api.route('/sensor-data/<vehicle_id>', methods=['GET'])
    def get_sensor_data(vehicle_id: str):
        """Get latest sensor data for a vehicle"""
        try:
            limit = request.args.get('limit', 10, type=int)
            
            data = firebase_client.get_latest_sensor_data(vehicle_id, limit)
            
            return jsonify({
                'vehicle_id': vehicle_id,
                'data': data,
                'count': len(data),
                'timestamp': datetime.now().isoformat()
            }), 200
            
        except Exception as e:
            logger.error(f"Error retrieving sensor data: {e}")
            return jsonify({'error': 'Internal server error'}), 500
    
    @api.route('/alerts/<vehicle_id>', methods=['GET'])
    def get_alerts(vehicle_id: str):
        """Get active alerts for a vehicle"""
        try:
            alerts = firebase_client.get_active_alerts(vehicle_id)
            
            return jsonify({
                'vehicle_id': vehicle_id,
                'alerts': alerts,
                'count': len(alerts),
                'timestamp': datetime.now().isoformat()
            }), 200
            
        except Exception as e:
            logger.error(f"Error retrieving alerts: {e}")
            return jsonify({'error': 'Internal server error'}), 500
    
    @api.route('/vehicle/<vehicle_id>/profile', methods=['GET'])
    def get_vehicle_profile(vehicle_id: str):
        """Get vehicle profile information"""
        try:
            profile = firebase_client.get_vehicle_profile(vehicle_id)
            
            if not profile:
                return jsonify({'error': 'Vehicle not found'}), 404
            
            return jsonify({
                'vehicle_id': vehicle_id,
                'profile': profile,
                'timestamp': datetime.now().isoformat()
            }), 200
            
        except Exception as e:
            logger.error(f"Error retrieving vehicle profile: {e}")
            return jsonify({'error': 'Internal server error'}), 500
    
    @api.route('/vehicle/<vehicle_id>/profile', methods=['PUT'])
    def update_vehicle_profile(vehicle_id: str):
        """Update vehicle profile information"""
        try:
            data = request.get_json()
            
            if not data:
                return jsonify({'error': 'No data provided'}), 400
            
            success = firebase_client.update_vehicle_profile(vehicle_id, data)
            
            if not success:
                return jsonify({'error': 'Failed to update vehicle profile'}), 500
            
            return jsonify({
                'status': 'success',
                'message': 'Vehicle profile updated',
                'vehicle_id': vehicle_id,
                'timestamp': datetime.now().isoformat()
            }), 200
            
        except Exception as e:
            logger.error(f"Error updating vehicle profile: {e}")
            return jsonify({'error': 'Internal server error'}), 500
    
    @api.route('/simulate-data/<vehicle_id>', methods=['POST'])
    def simulate_sensor_data(vehicle_id: str):
        """Generate and store simulated sensor data for testing"""
        try:
            # Get parameters from request
            data = request.get_json() or {}
            include_anomaly = data.get('include_anomaly', False)
            
            # Generate simulated data
            simulated_data = sensor_simulator.generate_data(include_anomaly)
            simulated_data['vehicle_id'] = vehicle_id
            
            # Store the data
            success = firebase_client.store_sensor_data(simulated_data)
            
            if not success:
                return jsonify({'error': 'Failed to store simulated data'}), 500
            
            # Perform anomaly detection
            anomaly_result = anomaly_detector.detect_anomaly(simulated_data)
            
            return jsonify({
                'status': 'success',
                'message': 'Simulated data generated and stored',
                'data': simulated_data,
                'anomaly_detection': anomaly_result,
                'timestamp': datetime.now().isoformat()
            }), 200
            
        except Exception as e:
            logger.error(f"Error simulating sensor data: {e}")
            return jsonify({'error': 'Internal server error'}), 500
    
    @api.route('/analytics/<vehicle_id>', methods=['GET'])
    def get_analytics(vehicle_id: str):
        """Get analytics and insights for a vehicle"""
        try:
            # Get recent sensor data
            recent_data = firebase_client.get_latest_sensor_data(vehicle_id, 100)
            
            if not recent_data:
                return jsonify({'error': 'No data available for analytics'}), 404
            
            # Calculate basic statistics
            analytics = {
                'vehicle_id': vehicle_id,
                'data_points': len(recent_data),
                'time_range': {
                    'start': recent_data[-1]['timestamp'] if recent_data else None,
                    'end': recent_data[0]['timestamp'] if recent_data else None
                },
                'sensor_averages': {},
                'anomaly_count': 0,
                'health_score': 85  # Mock health score
            }
            
            # Calculate sensor averages
            if recent_data:
                sensor_sums = {}
                for record in recent_data:
                    sensors = record.get('sensors', {})
                    for sensor, value in sensors.items():
                        if sensor not in sensor_sums:
                            sensor_sums[sensor] = []
                        sensor_sums[sensor].append(value)
                
                for sensor, values in sensor_sums.items():
                    analytics['sensor_averages'][sensor] = sum(values) / len(values)
            
            return jsonify(analytics), 200
            
        except Exception as e:
            logger.error(f"Error generating analytics: {e}")
            return jsonify({'error': 'Internal server error'}), 500
    
    @api.route('/statistics', methods=['GET'])
    def get_system_statistics():
        """Get overall system statistics"""
        try:
            stats = firebase_client.get_statistics()
            
            return jsonify({
                'system_statistics': stats,
                'timestamp': datetime.now().isoformat()
            }), 200
            
        except Exception as e:
            logger.error(f"Error retrieving statistics: {e}")
            return jsonify({'error': 'Internal server error'}), 500
    
    return api
