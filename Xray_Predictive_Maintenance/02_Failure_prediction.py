'''
We compute:
- Average temperature
- Maximum temperature
- Temperature trend (slope)
- Temperature instability (std deviation)
From this, we generate:
- Failure Risk Score (0–100%)
- Failure State → LOW | MEDIUM | HIGH
- Optional Predictive Alarm'''

from datetime import datetime, timezone
from c8y_api import CumulocityApi
from c8y_api.model import Measurement, Alarm, Event
import statistics

# 1️⃣ Connect to Cumulocity

c8y = CumulocityApi(
    base_url="https://accentureiot.eu-latest.cumulocity.com",
    tenant_id="t1260268785",
    username="anup.devlikar@accenture.com",
    password="Ascpdd@123"
)

DEVICE_ID = "611366645"

# 2️⃣ Fetch sensor data

start_time = datetime(2026, 1, 19, 0, 0, 0, tzinfo=timezone.utc)
end_time   = datetime(2026, 1, 21, 20, 0, 0, tzinfo=timezone.utc)


measurements = c8y.measurements.get_all(
    source=DEVICE_ID,
    date_from=start_time,
    date_to=end_time,
    page_size=2000
)

anode_temps = []

for m in measurements:
    if hasattr(m, "Temperature") and hasattr(m.Temperature, "temperature"):
        #anode_temps.append(m.Temperature.temperature.value)
        anode_temps.append({
            "time": m.time,
            "value": m.Temperature.temperature.value
        })

if len(anode_temps) < 10:
    print("Not enough data for failure prediction")
    exit()

temp_values = [t['value'] for t in anode_temps] #extracting only num values, to make it a dict

# 3️⃣ Feature Engineering

avg_temp = statistics.mean(temp_values)
max_temp = max(temp_values)
std_dev = statistics.stdev(temp_values)
temp_trend = (temp_values[-1] - temp_values[0]) / len(temp_values) # slope/Trend = last value - first value

# 4️⃣ Failure Risk Scoring

risk_score = 0

if avg_temp > 22:
    risk_score += 25

if max_temp > 26:
    risk_score += 30

if temp_trend > 0.05:
    risk_score += 25

if std_dev > 4:
    risk_score += 20

risk_score = min(risk_score, 100)

# 5️⃣ Failure Classification

if risk_score >= 50:
    failure_state = "HIGH_RISK"
elif risk_score >= 30:
    failure_state = "MEDIUM_RISK"
else:
    failure_state = "LOW_RISK"

print("Failure Risk Score:", risk_score)
print("Failure State:", failure_state)

# 6️⃣ Push Prediction to Cumulocity
prediction = Measurement(
    source=DEVICE_ID,
    time=datetime.now(timezone.utc),
    type="FailurePrediction",
    FailureRisk={
        "riskScore": {"value": risk_score, "unit": "%"},
        "avgTemp": {"value": avg_temp, "unit": "°C"},
        "maxTemp": {"value": max_temp, "unit": "°C"},
        "trend": {"value": round(temp_trend, 3)},
        "stdDev": {"value": round(std_dev, 2)}
    }
)
c8y.measurements.create(prediction)
print("Failure prediction measurement pushed")

#Push Failure State as an Event
event = Event(
    source=DEVICE_ID,
    type="FAILURE_RISK_STATE",
    text=f"Failure risk classified as {failure_state} (score={risk_score}%)",
    time=datetime.now(timezone.utc)
)

c8y.events.create(event)
print("Failure risk event pushed")

# 7️⃣ Predictive Alarm (optional)
if failure_state == "HIGH_RISK":
    alarm = Alarm(
        type="PREDICTED_FAILURE",
        severity="CRITICAL",
        text="High probability of anode failure within next 24–48 hours",
        source=DEVICE_ID,
        time=datetime.now(timezone.utc),
        status="ACTIVE"
    )
elif failure_state == "MEDIUM_RISK":
    alarm = Alarm(
        type="PREDICTED_FAILURE",
        severity="MAJOR",
        text="Medium probability of anode failure within next week",
        source=DEVICE_ID,
        time=datetime.now(timezone.utc),
        status="ACTIVE"
    )
else:
    alarm = Alarm(
        type="PREDICTED_FAILURE",
        severity="MINOR",
        text="Low probability of anode failure",
        source=DEVICE_ID,
        time=datetime.now(timezone.utc),
        status="ACTIVE"
    )
    
    c8y.alarms.create(alarm)
    print("Predictive failure alarm raised")




