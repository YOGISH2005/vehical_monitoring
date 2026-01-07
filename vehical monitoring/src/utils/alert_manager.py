"""
Alert Management System for Vehicle Monitoring
Handles alert generation, notification, and management
"""
import time
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from enum import Enum
from src.database.firebase_client import firebase_client
from src.utils.logger import setup_logger

logger = setup_logger(__name__)

class AlertSeverity(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class AlertType(Enum):
    BATTERY_FAILURE = "battery_failure"
    FUEL_LEAK = "fuel_leak"
    OIL_DEGRADATION = "oil_degradation"
    COOLANT_LEAK = "coolant_leak"
    OVERHEATING = "overheating"
    SYSTEM_ERROR = "system_error"
    MAINTENANCE_DUE = "maintenance_due"

class AlertManager:
    """
    Manages vehicle alerts and notifications
    """
    
    def __init__(self):
        self.alert_cooldown = {}  # Track alert cooldowns to prevent spam
        self.cooldown_duration = 300  # 5 minutes cooldown
        
        # Alert severity mapping
        self.severity_mapping = {
            "battery_failure": AlertSeverity.HIGH,
            "fuel_leak": AlertSeverity.CRITICAL,
            "oil_degradation": AlertSeverity.MEDIUM,
            "coolant_leak": AlertSeverity.HIGH,
            "overheating": AlertSeverity.CRITICAL,
            "unknown_anomaly": AlertSeverity.MEDIUM,
            "system_error": AlertSeverity.HIGH,
            "maintenance_due": AlertSeverity.LOW
        }
        
        # Alert messages
        self.alert_messages = {
            "battery_failure": "Battery voltage is critically low. Check battery and charging system.",
            "fuel_leak": "Rapid fuel loss detected. Stop vehicle immediately and check for leaks.",
            "oil_degradation": "Engine oil quality is poor. Schedule oil change soon.",
            "coolant_leak": "Coolant level is low. Check for leaks and refill coolant.",
            "overheating": "Engine temperature is dangerously high. Stop vehicle immediately.",
            "unknown_anomaly": "Unusual engine behavior detected. Have vehicle inspected.",
            "system_error": "Vehicle monitoring system error. Check sensor connections.",
            "maintenance_due": "Scheduled maintenance is due based on usage patterns."
        }
    
    def create_alert(self, 
                    vehicle_id: str, 
                    alert_type: str, 
                    sensor_data: Dict[str, Any],
                    anomaly_details: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Create a new alert
        
        Args:
            vehicle_id: Vehicle identifier
            alert_type: Type of alert
            sensor_data: Current sensor readings
            anomaly_details: ML model anomaly detection results
            
        Returns:
            Created alert data
        """
        
        # Check cooldown to prevent alert spam
        cooldown_key = f"{vehicle_id}_{alert_type}"
        current_time = time.time()
        
        if cooldown_key in self.alert_cooldown:
            if current_time - self.alert_cooldown[cooldown_key] < self.cooldown_duration:
                logger.debug(f"Alert {alert_type} for {vehicle_id} is in cooldown")
                return None
        
        # Update cooldown
        self.alert_cooldown[cooldown_key] = current_time
        
        # Determine severity
        severity = self.severity_mapping.get(alert_type, AlertSeverity.MEDIUM)
        
        # Create alert data
        alert_data = {
            "vehicle_id": vehicle_id,
            "alert_type": alert_type,
            "severity": severity.value,
            "message": self.alert_messages.get(alert_type, f"Alert: {alert_type}"),
            "sensor_data": sensor_data,
            "anomaly_details": anomaly_details,
            "status": "active",
            "created_at": datetime.now().isoformat(),
            "acknowledged": False,
            "resolved": False
        }
        
        # Store alert in database
        success = firebase_client.store_alert(alert_data)
        
        if success:
            logger.info(f"Alert created: {alert_type} for vehicle {vehicle_id}")
            
            # Send notifications based on severity
            self._send_notifications(alert_data)
            
            return alert_data
        else:
            logger.error(f"Failed to store alert: {alert_type} for vehicle {vehicle_id}")
            return None
    
    def _send_notifications(self, alert_data: Dict[str, Any]):
        """
        Send notifications for alerts based on severity
        
        Args:
            alert_data: Alert information
        """
        severity = alert_data["severity"]
        vehicle_id = alert_data["vehicle_id"]
        message = alert_data["message"]
        
        # In a real system, you would integrate with:
        # - SMS services (Twilio, AWS SNS)
        # - Email services (SendGrid, AWS SES)
        # - Push notification services (Firebase Cloud Messaging)
        # - Slack/Teams webhooks
        
        logger.info(f"NOTIFICATION [{severity.upper()}] Vehicle {vehicle_id}: {message}")
        
        if severity in ["high", "critical"]:
            # Send immediate notifications for high/critical alerts
            self._send_immediate_notification(alert_data)
        elif severity == "medium":
            # Send email notification for medium alerts
            self._send_email_notification(alert_data)
        # Low severity alerts are logged only
    
    def _send_immediate_notification(self, alert_data: Dict[str, Any]):
        """Send immediate notification (SMS, push, etc.)"""
        logger.warning(f"IMMEDIATE ALERT: {alert_data['message']}")
        # Implement SMS/push notification logic here
    
    def _send_email_notification(self, alert_data: Dict[str, Any]):
        """Send email notification"""
        logger.info(f"EMAIL ALERT: {alert_data['message']}")
        # Implement email notification logic here
    
    def acknowledge_alert(self, alert_id: str, acknowledged_by: str) -> bool:
        """
        Acknowledge an alert
        
        Args:
            alert_id: Alert identifier
            acknowledged_by: User who acknowledged the alert
            
        Returns:
            Success status
        """
        # In a real implementation, you would update the alert in the database
        logger.info(f"Alert {alert_id} acknowledged by {acknowledged_by}")
        return True
    
    def resolve_alert(self, alert_id: str, resolved_by: str, resolution_notes: str = "") -> bool:
        """
        Resolve an alert
        
        Args:
            alert_id: Alert identifier
            resolved_by: User who resolved the alert
            resolution_notes: Notes about the resolution
            
        Returns:
            Success status
        """
        # In a real implementation, you would update the alert in the database
        logger.info(f"Alert {alert_id} resolved by {resolved_by}: {resolution_notes}")
        return True
    
    def get_active_alerts(self, vehicle_id: str) -> List[Dict[str, Any]]:
        """
        Get active alerts for a vehicle
        
        Args:
            vehicle_id: Vehicle identifier
            
        Returns:
            List of active alerts
        """
        return firebase_client.get_active_alerts(vehicle_id)
    
    def get_alert_statistics(self, vehicle_id: str, days: int = 30) -> Dict[str, Any]:
        """
        Get alert statistics for a vehicle
        
        Args:
            vehicle_id: Vehicle identifier
            days: Number of days to analyze
            
        Returns:
            Alert statistics
        """
        # In a real implementation, you would query the database for historical alerts
        return {
            "total_alerts": 15,
            "critical_alerts": 2,
            "high_alerts": 5,
            "medium_alerts": 6,
            "low_alerts": 2,
            "resolved_alerts": 12,
            "average_resolution_time": "2.5 hours",
            "most_common_alert": "oil_degradation"
        }
    
    def check_maintenance_schedule(self, vehicle_id: str, sensor_data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Check if maintenance is due based on sensor data and usage patterns
        
        Args:
            vehicle_id: Vehicle identifier
            sensor_data: Current sensor readings
            
        Returns:
            Maintenance alert if due, None otherwise
        """
        # Simple maintenance logic based on oil quality
        oil_quality = sensor_data.get('sensors', {}).get('oil_quality', 100)
        
        if oil_quality < 30:
            return self.create_alert(
                vehicle_id=vehicle_id,
                alert_type="maintenance_due",
                sensor_data=sensor_data
            )
        
        return None

# Global alert manager instance
alert_manager = AlertManager()
