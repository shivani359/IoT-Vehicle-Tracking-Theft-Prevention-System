# IoT Vehicle Tracking & Theft Prevention System

ESP32 + NEO-6M GPS tracker with MQTT telemetry, remote engine LOCK/UNLOCK (relay), geofence and theft alerts.
Runs without hardware via the simulator, so the logic can be demonstrated and tested on any laptop.

## Architecture
GPS -> ESP32 -> MQTT -> Node-RED / dashboard -> alerts + control -> relay

## Folders
- `firmware/vehicle_tracker/` ESP32 Arduino code (non-blocking WiFi, LWT, fail-safe relay, refuses LOCK above 10 km/h)
- `simulator/simulate.py` simulated drive + theft scenario (`--mqtt` publishes to a broker)
- `dashboard/index.html` replay dashboard (open in a browser); `telemetry.json` is its data
- `nodered/geofence_function.js` haversine geofence function node
- `docs/sample_output.txt` real simulator output

## Run
    python3 simulator/simulate.py --out dashboard/telemetry.json

## Wiring (ESP32)
GPS TX -> GPIO16, GPS RX -> GPIO17, VCC 3.3 V (NEO-6M breakout), relay IN -> GPIO25, buzzer -> GPIO26.

## Fixes over the original brief
- Geofence uses real metres (haversine), not raw degrees (0.002 deg is about 220 m N-S but less E-W)
- WiFi/MQTT reconnect no longer blocks the loop
- Relay defaults to engine-enabled at boot; polarity is a one-line setting
- Unique MQTT topic prefix (public brokers are open to everyone)

## Safety
Use LED/motor for the demo. On a real vehicle, switch only a starter/ignition-enable relay rated for the load, with a fuse,
and never cut the engine while moving. Only install on a vehicle you own.
