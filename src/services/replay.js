import frames from './x500.json';
import { adaptDrone } from './adapters';

export const recorded = import.meta.env.VITE_X500_REPLAY === '1';
export const lastFrame = frames.length - 1;
const scenarios = { rogue: 'unknown_drone', unauthorized: 'unauthorized_control', spoofing: 'gps_spoof_jump' };
export function eventIndex(id) {
  return frames.findIndex(f => f.scenario === scenarios[id]);
}

export function replayFrame(state, index, running, changes = {}) {
  const seen = frames.slice(0, index + 1);
  const current = frames[index];
  const alerts = seen.flatMap(f => f.alerts).reverse()
    .map(a => ({ ...a, status: changes[a.id] || a.status }));
  const drones = [], flightPaths = {}, telemetryHistory = {};
  for (const id of new Set(seen.map(f => f.drone.id))) {
    const track = seen.filter(f => f.drone.id === id);
    const security = alerts.some(a => a.droneId === id && a.status !== 'Resolved') ? 'suspicious' : 'normal';
    drones.push(adaptDrone({ ...track.at(-1).drone, security, packet_count: track.length }));
    flightPaths[id] = track.map(f => [f.drone.lat, f.drone.lon]);
    telemetryHistory[id] = track.map(({ stamp, drone }) => ({
      time: stamp.slice(11, 19), altitude: drone.altitude_m, speed: drone.speed_mps, battery: drone.battery_pct
    }));
  }
  return { ...state, connectionMode: 'replay', index, changes, drones, flightPaths, telemetryHistory, alerts,
    gpsPoints: seen.map(f => f.point).filter(Boolean),
    trendSeries: seen.map((f,i) => ({ time: f.stamp.slice(11,19), threats: f.alerts.length,
      normal: f.alerts.length ? 0 : 1, suspicious: f.alerts.length ? 1 : 0 })),
    simulation: { isRunning: running && index < lastFrame, tickCount: index+1,
      tickIntervalMs: 2000, lastUpdated: current.stamp, source: 'X500 replay' },
    eventLog: alerts.map(a => ({ id: a.id, timestamp: a.timestamp, label: a.type, detail: a.description, tone: 'orange' })),
  };
}
