# Vehicular Engine Health Monitoring and Prediction System

## Overview
This project implements an IoT-enabled engine health monitoring and prediction system using Machine Learning for predictive analytics. The system monitors various engine parameters and predicts potential failures before they occur.

## Features
- Real-time sensor data simulation (voltage, fuel level, oil quality, water level, speed, temperature)
- Machine Learning-based anomaly detection and predictive maintenance
- Firebase integration for cloud storage and authentication
- REST API for data ingestion and retrieval
- Web-based user interface for drivers and service centers
- Real-time alerts and notifications

## System Architecture
```
Sensors → Microcontroller → REST API → Firebase → ML Models → User Applications
```

## Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd vehical-monitoring
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Configure environment variables:
```bash
cp .env.example .env
# Edit .env with your Firebase credentials
```

4. Run the application:
```bash
python main.py
```

## Usage
- Access the web interface at: http://localhost:5000
- API endpoints available at: http://localhost:5000/api
- View real-time sensor data and health predictions
- Receive alerts for potential engine issues

## Project Structure
```
├── src/
│   ├── sensors/          # Sensor simulation and data collection
│   ├── ml_models/        # Machine learning models
│   ├── api/              # REST API endpoints
│   ├── database/         # Firebase integration
│   ├── utils/            # Utility functions
│   └── web_app/          # Web application
├── tests/                # Unit tests
├── data/                 # Data storage
├── logs/                 # Application logs
├── config.py             # Configuration settings
├── main.py               # Main application entry point
└── requirements.txt      # Python dependencies
```

## Contributing
1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## License
This project is licensed under the MIT License.
