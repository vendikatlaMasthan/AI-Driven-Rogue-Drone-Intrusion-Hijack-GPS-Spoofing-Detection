function escapeCsv(value) {
  const str = String(value ?? '');
  if (/[",\n]/.test(str)) {
    return `"${str.replace(/"/g, '""')}"`;
  }
  return str;
}

export function downloadSampleReport({ drones, alerts }) {
  const generatedAt = new Date().toISOString();
  const totalRegistered = drones.filter((d) => d.registered).length;
  const suspiciousCount = drones.filter((d) => d.security === 'suspicious').length;

  const lines = [
    ['SAMPLE REPORT - DEMO / SIMULATED DATA ONLY'],
    ['System', 'DroneSOC - AI-Driven Rogue Drone Intrusion, Hijack & GPS Spoofing Detection System'],
    ['Generated At (UTC)', generatedAt],
    ['Note', 'All telemetry and alert records are pre-written simulated data for educational demonstration.'],
    [],
    ['SUMMARY METRICS'],
    ['Total Tracked Drones', drones.length],
    ['Registered Drones', totalRegistered],
    ['Unregistered Drones', drones.length - totalRegistered],
    ['Suspicious Drones', suspiciousCount],
    ['Total Alerts', alerts.length],
    ['Open / New Alerts', alerts.filter((a) => a.status === 'New').length],
    ['Acknowledged Alerts', alerts.filter((a) => a.status === 'Acknowledged').length],
    ['Resolved Alerts', alerts.filter((a) => a.status === 'Resolved').length],
    [],
    ['DRONE FLEET SNAPSHOT'],
    ['Drone ID', 'Name', 'Registered', 'Status', 'Connection', 'Security', 'Latitude', 'Longitude', 'Altitude (m)', 'Speed (m/s)', 'Battery (%)', 'Controller', 'Zone'],
    ...drones.map((d) => [
      d.id,
      d.name,
      d.registered ? 'Yes' : 'No',
      d.status,
      d.connection,
      d.security,
      d.lat.toFixed(4),
      d.lon.toFixed(4),
      d.altitude_m.toFixed(1),
      d.speed_mps.toFixed(1),
      Math.round(d.battery_pct),
      d.controller,
      d.zone || 'Bengaluru Sector',
    ]),
    [],
    ['ALERT & INCIDENT LOG'],
    ['Alert ID', 'Type', 'Drone ID', 'Severity', 'Status', 'Timestamp (ISO)', 'Description', 'Evidence'],
    ...alerts.map((a) => [
      a.id,
      a.type,
      a.droneId,
      a.severity,
      a.status,
      a.timestamp,
      a.description,
      typeof a.evidence === 'object' && a.evidence !== null
        ? JSON.stringify(a.evidence)
        : a.evidence,
    ]),
  ];

  const csvContent = lines.map((row) => row.map(escapeCsv).join(',')).join('\n');
  const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  const dateStamp = generatedAt.slice(0, 10);
  link.href = url;
  link.setAttribute('download', `dronesoc-sample-report-${dateStamp}.csv`);
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
}
