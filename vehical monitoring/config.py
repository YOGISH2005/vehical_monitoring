"""
Configuration file for Vehicular Engine Health Monitoring System
"""
import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # Firebase Configuration
    FIREBASE_CONFIG = {
        "apiKey": os.getenv("FIREBASE_API_KEY", "demo-api-key"),
        "authDomain": os.getenv("FIREBASE_AUTH_DOMAIN", "vehicle-monitoring-demo.firebaseapp.com"),
        "databaseURL": os.getenv("FIREBASE_DATABASE_URL", "https://vehicle-monitoring-demo-default-rtdb.firebaseio.com/"),
        "projectId": os.getenv("FIREBASE_PROJECT_ID", "vehicle-monitoring-demo"),
        "storageBucket": os.getenv("FIREBASE_STORAGE_BUCKET", "vehicle-monitoring-demo.appspot.com"),
        "messagingSenderId": os.getenv("FIREBASE_MESSAGING_SENDER_ID", "123456789"),
        "appId": os.getenv("FIREBASE_APP_ID", "1:123456789:web:abcdef123456")
    }
    
    # Flask Configuration
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key-change-in-production")
    DEBUG = os.getenv("DEBUG", "True").lower() == "true"
    
    # ML Model Configuration
    MODEL_UPDATE_INTERVAL = int(os.getenv("MODEL_UPDATE_INTERVAL", "3600"))  # seconds
    ANOMALY_THRESHOLD = float(os.getenv("ANOMALY_THRESHOLD", "0.7"))
    
    # Sensor Configuration
    SENSOR_DATA_INTERVAL = int(os.getenv("SENSOR_DATA_INTERVAL", "5"))  # seconds
    
    # Alert Configuration
    ALERT_COOLDOWN = int(os.getenv("ALERT_COOLDOWN", "300"))  # seconds
    
    # Sensor Thresholds
    SENSOR_THRESHOLDS = {
        "voltage": {"min": 11.5, "max": 14.5},  # Volts
        "fuel_level": {"min": 10, "max": 100},  # Percentage
        "oil_quality": {"min": 20, "max": 100},  # Percentage
        "water_level": {"min": 30, "max": 100},  # Percentage
        "speed": {"min": 0, "max": 200},  # km/h
        "temperature": {"min": 70, "max": 110}  # Celsius
    }
