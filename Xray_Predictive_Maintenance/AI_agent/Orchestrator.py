"""
ORCHESTRATOR
------------
Systemic, explainable flow of AI agents for
Hospital Equipment Predictive Maintenance (X-ray Anode)

Agents involved:
1. Monitoring Agent      → Builds digital twin state
2. Reasoning Agent       → AI-based risk assessment
3. Action Agent          → Platform actions (alarms)
4. Compliance Agent      → Regulatory-safe summary
5. Chat Agent            → Human-readable explanation
"""

from datetime import datetime, timezone
from c8y_api import CumulocityApi
from c8y_api.model import Alarm
import statistics
from monitoring_agent import build_machine_state
from reasoning_agent import assess_risk
from action_agent import execute_actions
from compliance_agent import generate_compliance_report
from chat_agent import explain_to_user

# Connect to Cumulocity
c8y = CumulocityApi(
    base_url="https://accentureiot.eu-latest.cumulocity.com",
    tenant_id="t1260268785",
    username="anup.devlikar@accenture.com",
    password="Ascpdd@123"
)

DEVICE_ID = "611366645"

start_time = datetime(2026, 1, 19, 0, 0, 0, tzinfo=timezone.utc)
end_time   = datetime(2026, 1, 21, 20, 0, 0, tzinfo=timezone.utc)

measurements = c8y.measurements.get_all(
    source=DEVICE_ID,
    date_from=start_time,
    date_to=end_time,
    page_size=2000
)

anode_temps = []

for m in measurements: # m is a Measurement object
  
    # Fragments are accessed as attributes
    if hasattr(m, "Temperature") and hasattr(m.Temperature, "temperature"):
        anode_temps.append({
            "time": m.time,
            "value": m.Temperature.temperature.value
        })

# 1. Fetch measurements (you already have this)
measurements = anode_temps  # list of {"time","value"}

# --------------------------------------------------
# INPUT: Sensor data (already fetched from Cumulocity)
# --------------------------------------------------

print("\n==============================")
print("🚀 AI AGENT ORCHESTRATION STARTED")
print("==============================\n")

print("📥 INPUT: Raw anode temperature sensor readings")
print(f"Total samples received: {len(anode_temps)}")
print("Sample readings:", anode_temps[:3], "...")

# --------------------------------------------------
# 1️⃣ MONITORING AGENT
# --------------------------------------------------

print("\n------------------------------")
print("1️⃣ MONITORING AGENT")
print("------------------------------")
print("Purpose: Convert raw sensor data into a digital twin state")

machine_state = build_machine_state(anode_temps)

print("✅ Digital Twin State Generated:")
for k, v in machine_state.items():
    print(f"   - {k}: {v}")

# --------------------------------------------------
# 2️⃣ REASONING AGENT (LLM)
# --------------------------------------------------

print("\n------------------------------")
print("2️⃣ REASONING AGENT (AI)")
print("------------------------------")
print("Purpose: Assess failure risk using domain knowledge + trends")

assessment = assess_risk(machine_state)

print("\n🤖 Reasoning Agent Output:")
print("🧠 AI Risk Assessment Result:")
for k, v in assessment.items():
     print(f"   - {k}: {v}") 

# --------------------------------------------------
# 3️⃣ ACTION AGENT
# --------------------------------------------------

print("\n------------------------------")
print("3️⃣ ACTION AGENT")
print("------------------------------")
print("Purpose: Take platform-level actions based on AI decision")

action_result = execute_actions(c8y, DEVICE_ID, assessment)

print("⚙️ Action Outcome:")
print(f"   {action_result}")

# --------------------------------------------------
# 4️⃣ COMPLIANCE AGENT (LLM)
# --------------------------------------------------

print("\n------------------------------")
print("4️⃣ COMPLIANCE AGENT (AI)")
print("------------------------------")
print("Purpose: Generate audit-safe, regulatory-compliant summary")

compliance_report = generate_compliance_report(
    machine_state=machine_state,
    assessment=assessment
)

print("📄 Compliance Summary Generated:")
print("--------------------------------")
print(compliance_report)
print("--------------------------------")

# --------------------------------------------------
# 5️⃣ CHAT AGENT (LLM)
# --------------------------------------------------

print("\n------------------------------")
print("5️⃣ CHAT AGENT (AI)")
print("------------------------------")
print("Purpose: Explain the situation in simple language to hospital staff")

chat_response = explain_to_user(
    machine_state=machine_state,
    assessment=assessment
)

print("💬 Chat Agent Response:")
print("--------------------------------")
print(chat_response)
print("--------------------------------")

# --------------------------------------------------
# END
# --------------------------------------------------

print("\n==============================")
print("✅ AI AGENT ORCHESTRATION COMPLETED")
print("==============================\n")
