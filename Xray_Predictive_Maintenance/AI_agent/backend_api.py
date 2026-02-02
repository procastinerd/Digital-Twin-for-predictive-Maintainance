"""
Flask Backend API for AI Predictive Maintenance Dashboard
---------------------------------------------------------
Provides REST endpoints for the dashboard to communicate with AI agents
"""

from flask import Flask, jsonify, request
from flask_cors import CORS
from datetime import datetime, timezone
from c8y_api import CumulocityApi
import json
import threading

# Import AI agents
from monitoring_agent import build_machine_state
from reasoning_agent import assess_risk
from action_agent import execute_actions
from compliance_agent import generate_compliance_report
from chat_agent import explain_to_user

app = Flask(__name__)
CORS(app)  # Enable CORS for frontend

# Cumulocity Configuration
c8y = CumulocityApi(
    base_url="https://accentureiot.eu-latest.cumulocity.com",
    tenant_id="t1260268785",
    username="anup.devlikar@accenture.com",
    password="Ascpdd@123"
)

DEVICE_ID = "611366645"

# Global variables to store latest results
latest_results = {
    "status": "idle",
    "progress": [],
    "sensor_data": [],
    "machine_state": {},
    "assessment": {},
    "compliance_report": "",
    "chat_response": "",
    "action_result": "",
    "timestamp": None
}

def fetch_sensor_data(start_time, end_time):
    """Fetch temperature measurements from Cumulocity"""
    measurements = c8y.measurements.get_all(
        source=DEVICE_ID,
        date_from=start_time,
        date_to=end_time,
        page_size=2000
    )
    
    anode_temps = []
    for m in measurements:
        if hasattr(m, "Temperature") and hasattr(m.Temperature, "temperature"):
            anode_temps.append({
                "time": m.time,
                "value": m.Temperature.temperature.value
            })
    
    return anode_temps

def run_agent_orchestration():
    """Run the complete AI agent orchestration"""
    global latest_results
    
    try:
        latest_results["status"] = "running"
        latest_results["progress"] = []
        
        # Step 1: Fetch sensor data
        latest_results["progress"].append({
            "step": 1,
            "name": "Fetching Sensor Data",
            "status": "running",
            "timestamp": datetime.now().isoformat()
        })
        
        start_time = datetime(2026, 1, 19, 0, 0, 0, tzinfo=timezone.utc)
        end_time = datetime(2026, 1, 21, 20, 0, 0, tzinfo=timezone.utc)
        
        sensor_data = fetch_sensor_data(start_time, end_time)
        latest_results["sensor_data"] = sensor_data
        
        latest_results["progress"][-1]["status"] = "completed"
        latest_results["progress"][-1]["result"] = f"{len(sensor_data)} data points collected"
        
        # Step 2: Monitoring Agent
        latest_results["progress"].append({
            "step": 2,
            "name": "Monitoring Agent - Digital Twin",
            "status": "running",
            "timestamp": datetime.now().isoformat()
        })
        
        machine_state = build_machine_state(sensor_data)
        latest_results["machine_state"] = machine_state
        
        latest_results["progress"][-1]["status"] = "completed"
        latest_results["progress"][-1]["result"] = machine_state
        
        # Step 3: Reasoning Agent
        latest_results["progress"].append({
            "step": 3,
            "name": "Reasoning Agent - AI Risk Assessment",
            "status": "running",
            "timestamp": datetime.now().isoformat()
        })
        
        assessment = assess_risk(machine_state)
        latest_results["assessment"] = assessment
        
        latest_results["progress"][-1]["status"] = "completed"
        latest_results["progress"][-1]["result"] = assessment
        
        # Step 4: Action Agent
        latest_results["progress"].append({
            "step": 4,
            "name": "Action Agent - Platform Actions",
            "status": "running",
            "timestamp": datetime.now().isoformat()
        })
        
        action_result = execute_actions(c8y, DEVICE_ID, assessment)
        latest_results["action_result"] = action_result
        
        latest_results["progress"][-1]["status"] = "completed"
        latest_results["progress"][-1]["result"] = action_result
        
        # Step 5: Compliance Agent
        latest_results["progress"].append({
            "step": 5,
            "name": "Compliance Agent - Regulatory Report",
            "status": "running",
            "timestamp": datetime.now().isoformat()
        })
        
        compliance_report = generate_compliance_report(machine_state, assessment)
        latest_results["compliance_report"] = compliance_report
        
        latest_results["progress"][-1]["status"] = "completed"
        latest_results["progress"][-1]["result"] = "Compliance report generated"
        
        # Step 6: Chat Agent
        latest_results["progress"].append({
            "step": 6,
            "name": "Chat Agent - User Explanation",
            "status": "running",
            "timestamp": datetime.now().isoformat()
        })
        
        chat_response = explain_to_user(machine_state, assessment)
        latest_results["chat_response"] = chat_response
        
        latest_results["progress"][-1]["status"] = "completed"
        latest_results["progress"][-1]["result"] = "Chat response generated"
        
        latest_results["status"] = "completed"
        latest_results["timestamp"] = datetime.now().isoformat()
        
    except Exception as e:
        latest_results["status"] = "error"
        latest_results["error"] = str(e)
        if latest_results["progress"]:
            latest_results["progress"][-1]["status"] = "error"
            latest_results["progress"][-1]["error"] = str(e)

@app.route('/api/sensor-data', methods=['GET'])
def get_sensor_data():
    """Get historical sensor data for graphs"""
    try:
        start_time = datetime(2026, 1, 19, 0, 0, 0, tzinfo=timezone.utc)
        end_time = datetime(2026, 1, 21, 20, 0, 0, tzinfo=timezone.utc)
        
        sensor_data = fetch_sensor_data(start_time, end_time)
        
        return jsonify({
            "success": True,
            "data": sensor_data,
            "count": len(sensor_data)
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

@app.route('/api/run-agents', methods=['POST'])
def run_agents():
    """Trigger AI agent orchestration"""
    try:
        # Run in background thread to avoid blocking
        thread = threading.Thread(target=run_agent_orchestration)
        thread.start()
        
        return jsonify({
            "success": True,
            "message": "Agent orchestration started"
        })
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

@app.route('/api/agent-status', methods=['GET'])
def get_agent_status():
    """Get current status of agent orchestration"""
    return jsonify({
        "success": True,
        "data": latest_results
    })

@app.route('/api/compliance-report', methods=['GET'])
def get_compliance_report():
    """Get compliance report"""
    return jsonify({
        "success": True,
        "data": {
            "report": latest_results.get("compliance_report", ""),
            "machine_state": latest_results.get("machine_state", {}),
            "assessment": latest_results.get("assessment", {}),
            "timestamp": latest_results.get("timestamp")
        }
    })

@app.route('/api/chat-response', methods=['GET'])
def get_chat_response():
    """Get chat agent response"""
    return jsonify({
        "success": True,
        "data": {
            "response": latest_results.get("chat_response", ""),
            "assessment": latest_results.get("assessment", {}),
            "timestamp": latest_results.get("timestamp")
        }
    })

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        "success": True,
        "status": "healthy",
        "timestamp": datetime.now().isoformat()
    })

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)