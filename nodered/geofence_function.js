// Node-RED function node: haversine geofence + locked-movement alert
const base = {lat: 12.9716, lon: 77.5946}, RADIUS = 200;
const rad = x => x * Math.PI / 180;
const a = Math.sin(rad(msg.payload.lat-base.lat)/2)**2 +
  Math.cos(rad(base.lat))*Math.cos(rad(msg.payload.lat))*Math.sin(rad(msg.payload.lon-base.lon)/2)**2;
const dist = 2*6371000*Math.asin(Math.sqrt(a));
const locked = flow.get('locked') || false;
if (locked && msg.payload.speed > 5) return {payload: `THEFT: moving ${msg.payload.speed} km/h while LOCKED`};
if (dist > RADIUS) return {payload: `Vehicle ${Math.round(dist)} m outside zone`};
return null;
