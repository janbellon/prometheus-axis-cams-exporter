#!/usr/bin/env python3
import requests
from requests.auth import HTTPDigestAuth
from prometheus_client import start_http_server, Gauge
import time
import json

CAMERAS_FILE = "cameras.json"
PORT = 9117
INTERVAL = 30  # secondes entre chaque refresh

camera_temp_gauge = Gauge(
    "axis_camera_temperature_celsius",
    "Temperature des capteurs de la caméra Axis en Celsius",
    ["name", "sensor_name"]
)

def load_cameras():
    with open(CAMERAS_FILE, "r") as f:
        file_content = f.read()
        f.close()
    return json.loads(file_content)

def fetch_camera_temperature(camera):
    url = f"http://{camera['ip']}/axis-cgi/temperaturecontrol.cgi"
    try:
        r = requests.get(url, auth=HTTPDigestAuth(camera['username'], camera['password']), timeout=5)
        r.raise_for_status()
        return r.text
    except Exception as e:
        print(f"[!] Erreur caméra {camera['name']}: {e}")
        return None

def parse_temperature(data):
    temps = []
    for line in data.splitlines():
        if ".Celsius=" in line:
            parts = line.split("=")
            sensor_key = parts[0].split(".")[1]
            value = float(parts[1])
            temps.append((sensor_key, value))
    return temps

def update_metrics(cameras):
    for cam in cameras:
        data = fetch_camera_temperature(cam)
        if not data:
            continue
        temps = parse_temperature(data)
        for sensor, value in temps:
            camera_temp_gauge.labels(name=cam['name'], sensor_name=sensor).set(value)

def main():
    cameras = load_cameras()
    start_http_server(PORT)
    print(f"[+] Prometheus exporter running on port {PORT}")
    while True:
        update_metrics(cameras)
        time.sleep(INTERVAL)

if __name__ == "__main__":
    main()
