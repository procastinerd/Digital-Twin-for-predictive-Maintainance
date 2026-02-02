import requests
from requests.auth import HTTPBasicAuth

BASE_URL = "https://accentureiot.eu-latest.cumulocity.com"
USERNAME = "anup.devlikar@accenture.com"
PASSWORD = "Ascpdd@123"
PARENT_DEVICE_ID = "281372601"

url = f"{BASE_URL}/inventory/managedObjects"
params = {
    "query": f"has(c8y_IsDevice) and bygroupid({PARENT_DEVICE_ID})",
    "pageSize": 50
}

response = requests.get(
    url,
    auth=HTTPBasicAuth(USERNAME, PASSWORD),
    params=params
)

children = response.json().get("managedObjects", [])

print("Child devices:")
for child in children:
    print(child["id"], "-", child["name"])
