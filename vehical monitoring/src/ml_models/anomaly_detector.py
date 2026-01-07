"""
Anomaly Detection and Predictive Maintenance ML Models
"""
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report
import joblib
import os
from datetime import datetime, timedelta
from typing import Dict, List, Any, Tuple
from config import Config
from src.utils.logger import setup_logger
from src.database.firebase_client import firebase_client

logger = setup_logger(__name__)

class AnomalyDetector:
    """
    Machine Learning based anomaly detection for vehicle engine health
    """
    
    def __init__(self):
        self.config = Config()
        self.isolation_forest = None
        self.random_forest = None
        self.scaler = StandardScaler()
        self.feature_columns = [
            'voltage', 'fuel_level', 'oil_quality', 
            'water_level', 'speed', 'temperature'
        ]
        self.model_trained = False
        self.model_path = "data/models"
        
        # Create model directory
        os.makedirs(self.model_path, exist_ok=True)
        
        # Try to load existing models
        self._load_models()
        
        # If no models exist, train with synthetic data
        if not self.model_trained:
            self._train_initial_models()
    
    def _generate_training_data(self, n_samples: int = 1000) -> pd.DataFrame:
        """
        Generate synthetic training data for initial model training
        
        Args:
            n_samples: Number of samples to generate
            
        Returns:
            DataFrame with training data
        """
        np.random.seed(42)  # For reproducible results
        
        data = []
        
        for i in range(n_samples):
            # Generate normal data (80% of samples)
            if i < n_samples * 0.8:
                sample = {
                    'voltage': np.random.normal(12.6, 0.3),
                    'fuel_level': np.random.uniform(20, 100),
                    'oil_quality': np.random.uniform(70, 100),
                    'water_level': np.random.uniform(80, 100),
                    'speed': np.random.uniform(0, 120),
                    'temperature': np.random.normal(90, 10),
                    'is_anomaly': 0
                }
            else:
                # Generate anomalous data (20% of samples)
                anomaly_type = np.random.choice([
                    'battery_failure', 'fuel_leak', 'oil_degradation',
                    'coolant_leak', 'overheating'
                ])
                
                if anomaly_type == 'battery_failure':
                    sample = {
                        'voltage': np.random.uniform(10.0, 11.5),
                        'fuel_level': np.random.uniform(20, 100),
                        'oil_quality': np.random.uniform(70, 100),
                        'water_level': np.random.uniform(80, 100),
                        'speed': np.random.uniform(0, 120),
                        'temperature': np.random.normal(90, 10),
                        'is_anomaly': 1
                    }
                elif anomaly_type == 'fuel_leak':
                    sample = {
                        'voltage': np.random.normal(12.6, 0.3),
                        'fuel_level': np.random.uniform(0, 15),
                        'oil_quality': np.random.uniform(70, 100),
                        'water_level': np.random.uniform(80, 100),
                        'speed': np.random.uniform(0, 120),
                        'temperature': np.random.normal(90, 10),
                        'is_anomaly': 1
                    }
                elif anomaly_type == 'oil_degradation':
                    sample = {
                        'voltage': np.random.normal(12.6, 0.3),
                        'fuel_level': np.random.uniform(20, 100),
                        'oil_quality': np.random.uniform(0, 30),
                        'water_level': np.random.uniform(80, 100),
                        'speed': np.random.uniform(0, 120),
                        'temperature': np.random.normal(90, 10),
                        'is_anomaly': 1
                    }
                elif anomaly_type == 'coolant_leak':
                    sample = {
                        'voltage': np.random.normal(12.6, 0.3),
                        'fuel_level': np.random.uniform(20, 100),
                        'oil_quality': np.random.uniform(70, 100),
                        'water_level': np.random.uniform(0, 40),
                        'speed': np.random.uniform(0, 120),
                        'temperature': np.random.normal(90, 10),
                        'is_anomaly': 1
                    }
                elif anomaly_type == 'overheating':
                    sample = {
                        'voltage': np.random.normal(12.6, 0.3),
                        'fuel_level': np.random.uniform(20, 100),
                        'oil_quality': np.random.uniform(70, 100),
                        'water_level': np.random.uniform(80, 100),
                        'speed': np.random.uniform(0, 120),
                        'temperature': np.random.uniform(115, 140),
                        'is_anomaly': 1
                    }
            
            data.append(sample)
        
        return pd.DataFrame(data)
    
    def _train_initial_models(self):
        """Train initial ML models with synthetic data"""
        logger.info("Training initial ML models with synthetic data...")
        
        # Generate training data
        df = self._generate_training_data(2000)
        
        # Prepare features and labels
        X = df[self.feature_columns]
        y = df['is_anomaly']
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )
        
        # Scale features
        X_train_scaled = self.scaler.fit_transform(X_train)
        X_test_scaled = self.scaler.transform(X_test)
        
        # Train Isolation Forest for unsupervised anomaly detection
        self.isolation_forest = IsolationForest(
            contamination=0.2,
            random_state=42,
            n_estimators=100
        )
        self.isolation_forest.fit(X_train_scaled)
        
        # Train Random Forest for supervised classification
        self.random_forest = RandomForestClassifier(
            n_estimators=100,
            random_state=42,
            max_depth=10
        )
        self.random_forest.fit(X_train_scaled, y_train)
        
        # Evaluate models
        rf_predictions = self.random_forest.predict(X_test_scaled)
        logger.info("Random Forest Classification Report:")
        logger.info(f"\n{classification_report(y_test, rf_predictions)}")
        
        # Save models
        self._save_models()
        self.model_trained = True
        
        logger.info("Initial ML models trained successfully!")
    
    def detect_anomaly(self, sensor_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Detect anomalies in sensor data
        
        Args:
            sensor_data: Dictionary containing sensor readings
            
        Returns:
            Anomaly detection results
        """
        try:
            # Extract sensor values
            if 'sensors' in sensor_data:
                sensors = sensor_data['sensors']
            else:
                sensors = sensor_data
            
            # Prepare feature vector
            features = np.array([[
                sensors.get('voltage', 12.6),
                sensors.get('fuel_level', 50),
                sensors.get('oil_quality', 80),
                sensors.get('water_level', 90),
                sensors.get('speed', 0),
                sensors.get('temperature', 85)
            ]])
            
            # Scale features
            features_scaled = self.scaler.transform(features)
            
            # Get predictions from both models
            isolation_pred = self.isolation_forest.predict(features_scaled)[0]
            isolation_score = self.isolation_forest.decision_function(features_scaled)[0]
            
            rf_pred = self.random_forest.predict(features_scaled)[0]
            rf_proba = self.random_forest.predict_proba(features_scaled)[0]
            
            # Determine if anomaly (isolation forest: -1 = anomaly, 1 = normal)
            is_anomaly = isolation_pred == -1 or rf_pred == 1
            
            # Calculate confidence score
            confidence = max(abs(isolation_score), max(rf_proba))
            
            # Determine anomaly type based on sensor values
            anomaly_type = self._classify_anomaly_type(sensors)
            
            result = {
                'is_anomaly': is_anomaly,
                'confidence': float(confidence),
                'anomaly_type': anomaly_type if is_anomaly else None,
                'isolation_score': float(isolation_score),
                'rf_probability': rf_proba.tolist(),
                'timestamp': datetime.now().isoformat(),
                'sensor_values': sensors
            }
            
            # Store result in database if it's an anomaly
            if is_anomaly:
                self._store_anomaly_alert(sensor_data, result)
            
            return result
            
        except Exception as e:
            logger.error(f"Error in anomaly detection: {e}")
            return {
                'is_anomaly': False,
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
    
    def _classify_anomaly_type(self, sensors: Dict[str, float]) -> str:
        """Classify the type of anomaly based on sensor values"""
        
        thresholds = self.config.SENSOR_THRESHOLDS
        
        if sensors.get('voltage', 12.6) < thresholds['voltage']['min']:
            return 'battery_failure'
        elif sensors.get('fuel_level', 50) < thresholds['fuel_level']['min']:
            return 'fuel_leak'
        elif sensors.get('oil_quality', 80) < thresholds['oil_quality']['min']:
            return 'oil_degradation'
        elif sensors.get('water_level', 90) < thresholds['water_level']['min']:
            return 'coolant_leak'
        elif sensors.get('temperature', 85) > thresholds['temperature']['max']:
            return 'overheating'
        else:
            return 'unknown_anomaly'
    
    def _store_anomaly_alert(self, sensor_data: Dict[str, Any], anomaly_result: Dict[str, Any]):
        """Store anomaly alert in database"""
        alert_data = {
            'vehicle_id': sensor_data.get('vehicle_id', 'unknown'),
            'alert_type': 'anomaly_detected',
            'severity': 'high' if anomaly_result['confidence'] > 0.8 else 'medium',
            'message': f"Anomaly detected: {anomaly_result['anomaly_type']}",
            'anomaly_details': anomaly_result,
            'sensor_data': sensor_data,
            'status': 'active'
        }
        
        firebase_client.store_alert(alert_data)
    
    def _save_models(self):
        """Save trained models to disk"""
        try:
            joblib.dump(self.isolation_forest, f"{self.model_path}/isolation_forest.pkl")
            joblib.dump(self.random_forest, f"{self.model_path}/random_forest.pkl")
            joblib.dump(self.scaler, f"{self.model_path}/scaler.pkl")
            logger.info("Models saved successfully")
        except Exception as e:
            logger.error(f"Error saving models: {e}")
    
    def _load_models(self):
        """Load trained models from disk"""
        try:
            if (os.path.exists(f"{self.model_path}/isolation_forest.pkl") and
                os.path.exists(f"{self.model_path}/random_forest.pkl") and
                os.path.exists(f"{self.model_path}/scaler.pkl")):
                
                self.isolation_forest = joblib.load(f"{self.model_path}/isolation_forest.pkl")
                self.random_forest = joblib.load(f"{self.model_path}/random_forest.pkl")
                self.scaler = joblib.load(f"{self.model_path}/scaler.pkl")
                self.model_trained = True
                logger.info("Models loaded successfully")
            
        except Exception as e:
            logger.error(f"Error loading models: {e}")
            self.model_trained = False
