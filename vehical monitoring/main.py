"""
Main application file for Vehicular Engine Health Monitoring System
"""
import threading
import time
from flask import Flask
from config import Config
from src.sensors.sensor_simulator import SensorSimulator
from src.ml_models.anomaly_detector import AnomalyDetector
from src.api.routes import create_api_routes
from src.web_app.app import create_web_app
from src.utils.logger import setup_logger

# Setup logging
logger = setup_logger(__name__)

class VehicleMonitoringSystem:
    def __init__(self):
        self.config = Config()
        self.sensor_simulator = SensorSimulator()
        self.anomaly_detector = AnomalyDetector()
        self.running = False
        
    def start_sensor_simulation(self):
        """Start the sensor data simulation in a separate thread"""
        def run_sensors():
            while self.running:
                try:
                    # Generate sensor data
                    sensor_data = self.sensor_simulator.generate_data()
                    
                    # Check for anomalies
                    anomaly_result = self.anomaly_detector.detect_anomaly(sensor_data)
                    
                    if anomaly_result['is_anomaly']:
                        logger.warning(f"Anomaly detected: {anomaly_result}")
                    
                    time.sleep(self.config.SENSOR_DATA_INTERVAL)
                    
                except Exception as e:
                    logger.error(f"Error in sensor simulation: {e}")
                    time.sleep(5)
        
        sensor_thread = threading.Thread(target=run_sensors, daemon=True)
        sensor_thread.start()
        logger.info("Sensor simulation started")
    
    def start_web_application(self):
        """Start the Flask web application"""
        app = Flask(__name__,
                   template_folder='src/web_app/templates',
                   static_folder='src/web_app/static')
        app.config.from_object(Config)
        
        # Register API routes
        api_bp = create_api_routes()
        app.register_blueprint(api_bp, url_prefix='/api')
        
        # Register web app routes
        web_bp = create_web_app()
        app.register_blueprint(web_bp)
        
        return app
    
    def run(self):
        """Run the complete vehicle monitoring system"""
        logger.info("Starting Vehicle Engine Health Monitoring System...")
        
        self.running = True
        
        # Start sensor simulation
        self.start_sensor_simulation()
        
        # Start web application
        app = self.start_web_application()
        
        logger.info("System started successfully!")
        logger.info("Access the web interface at: http://localhost:5000")
        logger.info("API endpoints available at: http://localhost:5000/api")
        
        # Run Flask app
        app.run(host='0.0.0.0', port=5000, debug=self.config.DEBUG)

if __name__ == "__main__":
    system = VehicleMonitoringSystem()
    system.run()
