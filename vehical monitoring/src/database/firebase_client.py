"""
Firebase client for Vehicle Monitoring System
Handles authentication and Firestore database operations
"""
import json
import os
from datetime import datetime
from typing import Dict, List, Any, Optional
from config import Config
from src.utils.logger import setup_logger

# For demo purposes, we'll create a mock Firebase client
# In production, you would use actual Firebase SDK

logger = setup_logger(__name__)

class MockFirebaseClient:
    """
    Mock Firebase client for demonstration purposes
    In production, replace with actual Firebase SDK integration
    """
    
    def __init__(self):
        self.config = Config()
        self.data_store = {}  # In-memory storage for demo
        self.users = {}  # Mock user storage
        self.connected = False
        self._initialize_demo_data()
    
    def _initialize_demo_data(self):
        """Initialize with some demo data"""
        self.data_store = {
            "sensor_data": [],
            "alerts": [],
            "vehicle_profiles": {
                "DEMO_VEHICLE_001": {
                    "vehicle_id": "DEMO_VEHICLE_001",
                    "make": "Toyota",
                    "model": "Camry",
                    "year": 2020,
                    "owner": "Demo User",
                    "created_at": datetime.now().isoformat()
                }
            }
        }
        self.connected = True
        logger.info("Mock Firebase client initialized")
    
    def authenticate_user(self, email: str, password: str) -> Dict[str, Any]:
        """
        Mock user authentication
        In production, use Firebase Auth
        """
        # Demo authentication - accepts any email/password
        user_data = {
            "uid": f"user_{hash(email) % 10000}",
            "email": email,
            "authenticated": True,
            "role": "driver" if "driver" in email else "service_center"
        }
        self.users[user_data["uid"]] = user_data
        logger.info(f"User authenticated: {email}")
        return user_data
    
    def store_sensor_data(self, data: Dict[str, Any]) -> bool:
        """
        Store sensor data in Firestore
        
        Args:
            data: Sensor data dictionary
            
        Returns:
            Success status
        """
        try:
            # Add document ID and storage timestamp
            data["doc_id"] = f"sensor_{len(self.data_store['sensor_data'])}"
            data["stored_at"] = datetime.now().isoformat()
            
            # Store in mock database
            self.data_store["sensor_data"].append(data)
            
            # Keep only last 1000 records for demo
            if len(self.data_store["sensor_data"]) > 1000:
                self.data_store["sensor_data"] = self.data_store["sensor_data"][-1000:]
            
            logger.debug(f"Stored sensor data for vehicle: {data.get('vehicle_id')}")
            return True
            
        except Exception as e:
            logger.error(f"Error storing sensor data: {e}")
            return False
    
    def get_latest_sensor_data(self, vehicle_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get latest sensor data for a vehicle
        
        Args:
            vehicle_id: Vehicle identifier
            limit: Number of records to return
            
        Returns:
            List of sensor data records
        """
        try:
            # Filter by vehicle_id and get latest records
            vehicle_data = [
                record for record in self.data_store["sensor_data"]
                if record.get("vehicle_id") == vehicle_id
            ]
            
            # Sort by timestamp (latest first) and limit
            vehicle_data.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
            return vehicle_data[:limit]
            
        except Exception as e:
            logger.error(f"Error retrieving sensor data: {e}")
            return []
    
    def store_alert(self, alert_data: Dict[str, Any]) -> bool:
        """
        Store alert in database
        
        Args:
            alert_data: Alert information
            
        Returns:
            Success status
        """
        try:
            alert_data["alert_id"] = f"alert_{len(self.data_store['alerts'])}"
            alert_data["created_at"] = datetime.now().isoformat()
            
            self.data_store["alerts"].append(alert_data)
            
            # Keep only last 500 alerts
            if len(self.data_store["alerts"]) > 500:
                self.data_store["alerts"] = self.data_store["alerts"][-500:]
            
            logger.info(f"Alert stored: {alert_data.get('message')}")
            return True
            
        except Exception as e:
            logger.error(f"Error storing alert: {e}")
            return False
    
    def get_active_alerts(self, vehicle_id: str) -> List[Dict[str, Any]]:
        """
        Get active alerts for a vehicle
        
        Args:
            vehicle_id: Vehicle identifier
            
        Returns:
            List of active alerts
        """
        try:
            active_alerts = [
                alert for alert in self.data_store["alerts"]
                if alert.get("vehicle_id") == vehicle_id and alert.get("status") == "active"
            ]
            
            return sorted(active_alerts, key=lambda x: x.get("created_at", ""), reverse=True)
            
        except Exception as e:
            logger.error(f"Error retrieving alerts: {e}")
            return []
    
    def get_vehicle_profile(self, vehicle_id: str) -> Optional[Dict[str, Any]]:
        """
        Get vehicle profile information
        
        Args:
            vehicle_id: Vehicle identifier
            
        Returns:
            Vehicle profile data or None
        """
        return self.data_store["vehicle_profiles"].get(vehicle_id)
    
    def update_vehicle_profile(self, vehicle_id: str, profile_data: Dict[str, Any]) -> bool:
        """
        Update vehicle profile
        
        Args:
            vehicle_id: Vehicle identifier
            profile_data: Profile data to update
            
        Returns:
            Success status
        """
        try:
            if vehicle_id in self.data_store["vehicle_profiles"]:
                self.data_store["vehicle_profiles"][vehicle_id].update(profile_data)
            else:
                profile_data["vehicle_id"] = vehicle_id
                profile_data["created_at"] = datetime.now().isoformat()
                self.data_store["vehicle_profiles"][vehicle_id] = profile_data
            
            logger.info(f"Vehicle profile updated: {vehicle_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error updating vehicle profile: {e}")
            return False
    
    def get_statistics(self) -> Dict[str, Any]:
        """Get database statistics"""
        return {
            "total_sensor_records": len(self.data_store["sensor_data"]),
            "total_alerts": len(self.data_store["alerts"]),
            "total_vehicles": len(self.data_store["vehicle_profiles"]),
            "connected": self.connected
        }

# Global Firebase client instance
firebase_client = MockFirebaseClient()
