"""
Sensor Simulator for Vehicular Engine Health Monitoring
Simulates various engine sensors: voltage, fuel level, oil quality, water level, speed, temperature
"""
import random
import time
import math
from datetime import datetime
from typing import Dict, Any
from config import Config

class SensorSimulator:
    def __init__(self):
        self.config = Config()
        self.thresholds = self.config.SENSOR_THRESHOLDS
        
        # Initialize sensor states
        self.current_state = {
            "voltage": 12.5,
            "fuel_level": 75.0,
            "oil_quality": 85.0,
            "water_level": 90.0,
            "speed": 0.0,
            "temperature": 85.0
        }
        
        # Simulation parameters
        self.engine_running = False
        self.trip_duration = 0
        self.wear_factor = 0.0  # Simulates engine wear over time
        
    def simulate_normal_operation(self) -> Dict[str, float]:
        """Simulate normal engine operation with realistic variations"""
        
        # Voltage: Slight variations around 12.6V (healthy battery)
        self.current_state["voltage"] = 12.6 + random.uniform(-0.3, 0.3)
        
        # Fuel level: Gradually decreases during operation
        if self.engine_running:
            fuel_consumption = random.uniform(0.01, 0.05)  # 0.01-0.05% per reading
            self.current_state["fuel_level"] = max(0, self.current_state["fuel_level"] - fuel_consumption)
        
        # Oil quality: Gradually degrades over time
        oil_degradation = random.uniform(0.001, 0.005)
        self.current_state["oil_quality"] = max(0, self.current_state["oil_quality"] - oil_degradation)
        
        # Water level: Slight evaporation during operation
        if self.engine_running:
            water_loss = random.uniform(0.001, 0.01)
            self.current_state["water_level"] = max(0, self.current_state["water_level"] - water_loss)
        
        # Speed: Realistic driving patterns
        if self.engine_running:
            # Simulate varying speeds
            speed_change = random.uniform(-5, 5)
            self.current_state["speed"] = max(0, min(120, self.current_state["speed"] + speed_change))
        else:
            self.current_state["speed"] = 0
        
        # Temperature: Engine temperature based on operation
        if self.engine_running:
            target_temp = 90 + (self.current_state["speed"] * 0.1)  # Higher speed = higher temp
            temp_change = (target_temp - self.current_state["temperature"]) * 0.1
            self.current_state["temperature"] = self.current_state["temperature"] + temp_change + random.uniform(-2, 2)
        else:
            # Cool down when engine is off
            ambient_temp = 25
            cooling_rate = (self.current_state["temperature"] - ambient_temp) * 0.05
            self.current_state["temperature"] = max(ambient_temp, self.current_state["temperature"] - cooling_rate)
        
        return self.current_state.copy()
    
    def simulate_anomaly_scenarios(self) -> Dict[str, float]:
        """Simulate various anomaly scenarios"""
        
        anomaly_type = random.choice([
            "battery_failure", "fuel_leak", "oil_degradation", 
            "coolant_leak", "overheating", "normal"
        ])
        
        if anomaly_type == "battery_failure":
            self.current_state["voltage"] = random.uniform(10.5, 11.5)  # Low voltage
            
        elif anomaly_type == "fuel_leak":
            # Rapid fuel loss
            self.current_state["fuel_level"] = max(0, self.current_state["fuel_level"] - random.uniform(1, 3))
            
        elif anomaly_type == "oil_degradation":
            # Poor oil quality
            self.current_state["oil_quality"] = random.uniform(10, 30)
            
        elif anomaly_type == "coolant_leak":
            # Low water level
            self.current_state["water_level"] = random.uniform(10, 40)
            
        elif anomaly_type == "overheating":
            # High temperature
            self.current_state["temperature"] = random.uniform(115, 130)
        
        return self.current_state.copy()
    
    def generate_data(self, include_anomaly: bool = None) -> Dict[str, Any]:
        """Generate sensor data with timestamp and metadata"""
        
        # Determine if this should be an anomaly (10% chance by default)
        if include_anomaly is None:
            include_anomaly = random.random() < 0.1
        
        # Update engine running state randomly
        if random.random() < 0.05:  # 5% chance to change state
            self.engine_running = not self.engine_running
        
        # Generate sensor readings
        if include_anomaly:
            sensor_data = self.simulate_anomaly_scenarios()
        else:
            sensor_data = self.simulate_normal_operation()
        
        # Add metadata
        data_packet = {
            "timestamp": datetime.now().isoformat(),
            "vehicle_id": "DEMO_VEHICLE_001",
            "engine_running": self.engine_running,
            "trip_duration": self.trip_duration,
            "sensors": sensor_data,
            "is_simulated": True
        }
        
        # Update trip duration
        if self.engine_running:
            self.trip_duration += self.config.SENSOR_DATA_INTERVAL
        else:
            self.trip_duration = 0
        
        return data_packet
    
    def get_sensor_status(self) -> Dict[str, str]:
        """Get current status of all sensors"""
        status = {}
        
        for sensor, value in self.current_state.items():
            threshold = self.thresholds.get(sensor, {})
            min_val = threshold.get("min", 0)
            max_val = threshold.get("max", 100)
            
            if value < min_val:
                status[sensor] = "LOW"
            elif value > max_val:
                status[sensor] = "HIGH"
            else:
                status[sensor] = "NORMAL"
        
        return status
    
    def reset_simulation(self):
        """Reset simulation to initial state"""
        self.__init__()
