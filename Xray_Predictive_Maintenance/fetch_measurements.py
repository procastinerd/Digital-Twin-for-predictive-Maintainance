import requests
import pandas as pd
from requests.auth import HTTPBasicAuth

# -------- CONFIG --------
BASE_URL = "https://accentureiot.eu-latest.cumulocity.com"
USERNAME = "anup.devlikar@accenture.com"
PASSWORD = "Ascpdd@123"
DEVICE_ID = "281372601"
# ------------------------

url = f"{BASE_URL}/measurement/measurements"
params = {
    "source": DEVICE_ID,
    "pageSize": 20
}

response = requests.get(
    url,
    auth=HTTPBasicAuth(USERNAME, PASSWORD),
    params=params
)

data = response.json()

#fetching measurements from cumulocity
""" print("Fetched measurements:", len(data.get("measurements", [])))
measurement1 = data["measurements"][0]
print(measurement1)
measurement2 = data["measurements"][1]
print(measurement2)
measurement3 = data["measurements"][2]
print(measurement3) """

#extracting tube temperature readings
tube_temps = []

for m in data["measurements"]:
    if "XRayTube" in m:
        tube_temps.append(m["XRayTube"]["temperature"]["value"])

print("Tube temperature readings:", tube_temps)

#Calculate Health Summary (THIS IS THE TWIN)
import statistics

avg_temp = statistics.mean(tube_temps)
max_temp = max(tube_temps)

print("Avg tube temp:", avg_temp)
print("Max tube temp:", max_temp)
