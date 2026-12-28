export function formatTime(isoString) {
  if (!isoString) return '—';
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return '—';
  return date.toLocaleTimeString([], {
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hour12: false,
  });
}

export function formatShortTime(isoString) {
  if (!isoString) return '—';
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return '—';
  return date.toLocaleTimeString([], {
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
  });
}

export function formatRelativeTime(isoString) {
  if (!isoString) return '—';
  const diffMs = Date.now() - new Date(isoString).getTime();
  const diffSec = Math.max(0, Math.floor(diffMs / 1000));
  if (diffSec < 10) return 'Just now';
  if (diffSec < 60) return `${diffSec}s ago`;
  const diffMin = Math.floor(diffSec / 60);
  if (diffMin < 60) return `${diffMin}m ago`;
  const diffHr = Math.floor(diffMin / 60);
  if (diffHr < 24) return `${diffHr}h ago`;
  return `${Math.floor(diffHr / 24)}d ago`;
}

export function formatCoord(value) {
  return typeof value === 'number' ? value.toFixed(4) : '—';
}

export function getDroneMarkerVisual(drone) {
  if (drone.security === 'suspicious') {
    return {
      color: '#EF4444',
      label: 'Suspicious',
      pulse: true,
    };
  }
  if (drone.connection === 'weak') {
    return {
      color: '#F59E0B',
      label: 'Weak Signal',
      pulse: false,
    };
  }
  if (drone.connection === 'lost' || drone.status === 'inactive') {
    return {
      color: '#64748B',
      label: drone.connection === 'lost' ? 'Signal Lost' : 'Inactive',
      pulse: false,
    };
  }
  return {
    color: '#22D3EE',
    label: 'Normal',
    pulse: false,
  };
}

export function severityRank(severity) {
  switch (severity) {
    case 'Critical':
      return 4;
    case 'High':
      return 3;
    case 'Medium':
      return 2;
    case 'Low':
      return 1;
    default:
      return 0;
  }
}

export function clamp(value, min, max) {
  return Math.min(max, Math.max(min, value));
}
