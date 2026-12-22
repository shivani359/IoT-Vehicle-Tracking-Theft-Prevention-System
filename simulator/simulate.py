#!/usr/bin/env python3
"""Vehicle tracker simulator: GPS + geofence + remote LOCK + theft detection.
No hardware or internet needed. Optional: --mqtt publishes to a broker (pip install paho-mqtt)."""
import json, math, argparse, time, os

BASE = (12.9716, 77.5946)      # geofence centre (same as the project brief)
RADIUS_M = 200                  # geofence radius
SPEED_ALERT_KMH = 5             # speed while LOCK active -> buzzer

def haversine(a, b):
    R = 6371000.0
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    dp, dl = p2 - p1, math.radians(b[1] - a[1])
    h = math.sin(dp/2)**2 + math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2
    return 2 * R * math.asin(math.sqrt(h))

def move(pos, speed_kmh, heading_deg, dt=2):
    d = speed_kmh / 3.6 * dt
    dlat = d * math.cos(math.radians(heading_deg)) / 111320
    dlon = d * math.sin(math.radians(heading_deg)) / (111320 * math.cos(math.radians(pos[0])))
    return (pos[0] + dlat, pos[1] + dlon)

def scenario():
    """(tick, command) timeline: drive, owner parks + LOCKs, thief tows/drives, owner UNLOCKs."""
    plan = []
    plan += [(30, 0, 0)] * 6          # parked at home
    plan += [(35, 80, 0)] * 8         # normal owner trip (speed, heading ~ east)
    plan += [(0, 0, 0)] * 4           # owner parks outside zone
    plan += [(0, 0, 0)] * 3           # LOCK sent here
    plan += [(18, 60, 1)] * 10        # theft attempt while locked
    plan += [(0, 0, 0)] * 3
    return plan

def run(mqtt_client=None):
    pos, locked, alerts, rows = BASE, False, [], []
    plan = [(0, 0, 0)] * 6 + [(32, 70, 0)] * 8 + [(0, 0, 0)] * 4 + [(0, 0, 0)] * 3 \
         + [(22, 150, 0)] * 10 + [(0, 0, 0)] * 3
    lock_tick, unlock_tick = 18, 33
    outside = False
    for t, (spd, hdg, _) in enumerate(plan):
        cmd = None
        if t == lock_tick:   locked, cmd = True,  "LOCK"
        if t == unlock_tick: locked, cmd = False, "UNLOCK"
        pos = move(pos, spd, hdg)
        dist = haversine(BASE, pos)
        ev = []
        if cmd: ev.append(f"CMD {cmd} -> relay {'OPEN (engine cut)' if cmd=='LOCK' else 'CLOSED (engine enabled)'}")
        if dist > RADIUS_M and not outside:
            outside = True;  ev.append(f"ALERT geofence breach: {dist:.0f} m from base")
        if dist <= RADIUS_M and outside: outside = False; ev.append("INFO back inside geofence")
        if locked and spd > SPEED_ALERT_KMH:
            ev.append(f"THEFT movement while LOCKED at {spd} km/h -> buzzer + Telegram/SMS")
        rec = {"t": t*2, "lat": round(pos[0], 6), "lon": round(pos[1], 6), "speed": spd,
               "dist": round(dist, 1), "locked": locked, "events": ev}
        rows.append(rec)
        print(f"[t+{t*2:>3}s] lat={rec['lat']:.6f} lon={rec['lon']:.6f} spd={spd:>3} km/h "
              f"dist={dist:>6.1f} m  {'LOCKED  ' if locked else 'UNLOCKED'}", *[f"\n          >> {e}" for e in ev])
        if mqtt_client:
            mqtt_client.publish("vehicle/data", json.dumps({k: rec[k] for k in ("lat","lon","speed")}))
            for e in ev: mqtt_client.publish("vehicle/status", e)
            time.sleep(0.5)
    return rows

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--mqtt", action="store_true")
    ap.add_argument("--out", default="telemetry.json"); a = ap.parse_args()
    cli = None
    if a.mqtt:
        import paho.mqtt.client as mqtt
        cli = mqtt.Client(); cli.connect("broker.hivemq.com", 1883); cli.loop_start()
    rows = run(cli)
    json.dump(rows, open(a.out, "w"), indent=1)
    breaches = sum(any("geofence" in e for e in r["events"]) for r in rows)
    theft = sum(any("THEFT" in e for e in r["events"]) for r in rows)
    print(f"\nSummary: {len(rows)} samples | geofence breaches: {breaches} | theft alerts: {theft} | saved {a.out}")
