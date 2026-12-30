import { formatShortTime } from '../utils/formatters';

export const SCENARIO_TO_BACKEND = {
  normal: 'normal',
  rogue: 'unknown_drone',
  spoofing: 'gps_spoof_jump',
  unauthorized: 'unauthorized_control',
  comm_failure: 'comm_loss',
  replay: 'control_replay',
  abnormal_speed: 'abnormal_speed',
  gps_drift: 'gps_spoof_drift',
};

export function adaptDrone(raw) {
  if (!raw) return null;
  return {
    id: raw.id,
    name: raw.name || raw.id,
    registered: Boolean(raw.registered),
    status: raw.status || 'inactive',
    connection: raw.connection || 'online',
    security: raw.security || 'normal',
    lat: Number(raw.lat ?? 12.9716),
    lon: Number(raw.lon ?? 77.5946),
    altitude_m: Number(raw.altitude_m ?? 0),
    speed_mps: Number(raw.speed_mps ?? 0),
    heading_deg: Number(raw.heading_deg ?? 0),
    battery_pct: Number(raw.battery_pct ?? 0),
    signal_dbm: raw.signal_dbm != null ? Number(raw.signal_dbm) : null,
    controller: raw.controller || 'UNKNOWN',
    zone: raw.zone || 'Bengaluru Sector',
    anomaly_score: raw.anomaly_score != null ? Number(raw.anomaly_score) : null,
    packet_count: raw.packet_count !== undefined ? Number(raw.packet_count) : 0,
    lastSeen: raw.lastSeen || new Date().toISOString(),
  };
}

export function adaptAlert(raw) {
  if (!raw) return null;
  return {
    id: raw.id,
    type: raw.type,
    droneId: raw.droneId,
    severity: raw.severity || 'Medium',
    status: raw.status || 'New',
    timestamp: raw.timestamp || new Date().toISOString(),
    description: raw.description || '',
    evidence: raw.evidence ?? null,
  };
}

export function adaptTrendSeries(stats) {
  const list = stats?.trend_per_minute;
  if (!Array.isArray(list) || list.length === 0) return [];
  return list.map((pt) => ({
    time: pt.time,
    threats: Number(pt.threats ?? 0),
    normal: Number(pt.normal ?? 0),
    suspicious: Number(pt.suspicious ?? 0),
  }));
}

export function adaptSimStatus(raw) {
  if (!raw) return null;
  return {
    isRunning: Boolean(raw.is_running),
    source: raw.source || null,
    tickIntervalMs: Number(raw.tick_interval_ms ?? 2000),
    tickCount: Number(raw.tick_count ?? 0),
    packetsEmitted: Number(raw.packets_emitted ?? 0),
    lastUpdated: raw.last_updated || new Date().toISOString(),
    activeScenario: raw.active_scenario || null,
  };
}

export function formatEvidenceSummary(evidence) {
  if (!evidence) return '';
  if (typeof evidence === 'string') return evidence;
  if (typeof evidence === 'object') {
    const entries = Object.entries(evidence).filter(
      ([, v]) => v !== null && v !== undefined && typeof v !== 'object'
    );
    return entries
      .slice(0, 4)
      .map(([k, v]) => `${k}=${v}`)
      .join(' · ');
  }
  return String(evidence);
}

export function formatShortLabel(isoString) {
  return formatShortTime(isoString);
}
