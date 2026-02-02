from datetime import datetime, timezone
from c8y_api import CumulocityApi
from c8y_api.model import Alarm
import statistics

# Connect to Cumulocity
c8y = CumulocityApi(
    base_url="https://accentureiot.eu-latest.cumulocity.com",
    tenant_id="t1260268785",
    username="anup.devlikar@accenture.com",
    password="Ascpdd@123"
)

# Fetch measurements from child device directly linked to X-Ray machine
DEVICE_ID = "611366645"

start_time = datetime(2026, 1, 19, 0, 0, 0, tzinfo=timezone.utc)
end_time   = datetime(2026, 1, 21, 20, 0, 0, tzinfo=timezone.utc)

measurements = c8y.measurements.get_all(
    source=DEVICE_ID,
    date_from=start_time,
    date_to=end_time,
    page_size=2000
)

print("Total measurements fetched:", len(measurements))

# Extract Anode Temperature/sensor values
anode_temps = []

for m in measurements: # m is a Measurement object
  
    # Fragments are accessed as attributes
    if hasattr(m, "Temperature") and hasattr(m.Temperature, "temperature"):
        anode_temps.append({
            "time": m.time,
            "value": m.Temperature.temperature.value
        })

'''print("Anode temperature readings:", anode_temps)'''
print("Total readings:", len(anode_temps)) 

#print(measurements[0].__dict__)

#fixing mean error
if len(anode_temps) == 0:
    print("No anode temperature data found!")
else:
    # extract just the numeric values
    temp_values = [t['value'] for t in anode_temps]
    
    avg_temp = statistics.mean(temp_values)
    max_temp = max(temp_values)

    twin_state = {
        "avg_anode_temp_24h": avg_temp,
        "max_anode_temp_24h": max_temp
    }

    print("Digital Twin State:", twin_state)

#pushing alerts to UI as alerts
def push_alarm(device_id, alarm_type, severity, text):
    alarm = Alarm(
        type=alarm_type,
        severity=severity,          # "MINOR" | "MAJOR" | "CRITICAL"
        text=text,
        source=device_id,
        time=datetime.now(timezone.utc),
        status="ACTIVE"
    )

    c8y.alarms.create(alarm)
    print(f"Alarm pushed: {alarm_type} ({severity})")

#Monitoring agent
alerts = []

if twin_state["avg_anode_temp_24h"] > 20:
    alerts.append(("HIGH_ANODE_TEMP", "MAJOR", "Average anode temperature too high"))

if twin_state["max_anode_temp_24h"] > 25:
    alerts.append(("CRITICAL_ANODE_TEMP", "CRITICAL", "Anode temperature exceeded safe limit"))

if alerts:
    status = "ALERT"
    for alarm_type, severity, text in alerts:
        push_alarm(DEVICE_ID, alarm_type, severity, text)
else:
    status = "NORMAL"

print("Monitoring Status:", status)
print("Alerts:", alerts)

# Summary of implemented features:
#✅ Data ingestion
#✅ Digital twin aggregation
#✅ Threshold-based monitoring
#✅ Platform-native alarms in Cumulocity