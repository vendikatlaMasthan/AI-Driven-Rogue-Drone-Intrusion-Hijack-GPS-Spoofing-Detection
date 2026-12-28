import { BENGALURU_CENTER } from '../../data/sampleData';
import { getDroneMarkerVisual } from '../../utils/formatters';

const MAX_RANGE_KM = 8.5;

function toRadarPosition(lat, lon) {
  const [cLat, cLon] = BENGALURU_CENTER;
  const kmPerDegLat = 111.0;
  const kmPerDegLon = 111.0 * Math.cos((cLat * Math.PI) / 180);

  const dxKm = (lon - cLon) * kmPerDegLon;
  const dyKm = (lat - cLat) * kmPerDegLat;

  // Map to percentage of SVG viewBox (center = 100,100, radius = 84)
  const scale = 84 / MAX_RANGE_KM;
  const rawX = dxKm * scale;
  const rawY = -dyKm * scale;
  const dist = Math.hypot(rawX, rawY);
  const clampedDist = Math.min(dist, 80);
  const ratio = dist > 0 ? clampedDist / dist : 0;

  return {
    x: 100 + rawX * ratio,
    y: 100 + rawY * ratio,
    distanceKm: Math.hypot(dxKm, dyKm),
  };
}

export function TacticalRadar({ drones, isRunning = true, selectedDroneId = null, onSelectDrone }) {
  return (
    <div className="flex flex-col items-center">
      <div className="relative aspect-square w-full max-w-[270px] overflow-hidden rounded-full border border-cyan-500/30 bg-[#040B16] shadow-[inset_0_0_32px_rgba(34,211,238,0.08)]">
        {/* Rotating Sweep Beam */}
        <div
          className={`radar-sweep-cone absolute inset-0 rounded-full ${
            isRunning ? 'animate-radar-sweep' : ''
          }`}
          style={{ opacity: isRunning ? 1 : 0.3 }}
          aria-hidden="true"
        />

        {/* SVG Tactical Rings & Blips */}
        <svg viewBox="0 0 200 200" className="relative z-10 h-full w-full" role="img" aria-label="Tactical radar plotting nearby drones around Bengaluru center">
          {/* Concentric Range Rings */}
          <circle cx="100" cy="100" r="28" fill="none" stroke="rgba(34,211,238,0.18)" strokeWidth="0.7" />
          <circle cx="100" cy="100" r="56" fill="none" stroke="rgba(34,211,238,0.18)" strokeWidth="0.7" />
          <circle cx="100" cy="100" r="84" fill="none" stroke="rgba(34,211,238,0.28)" strokeWidth="0.9" />

          {/* Crosshairs */}
          <line x1="16" y1="100" x2="184" y2="100" stroke="rgba(34,211,238,0.16)" strokeWidth="0.7" strokeDasharray="3 3" />
          <line x1="100" y1="16" x2="100" y2="184" stroke="rgba(34,211,238,0.16)" strokeWidth="0.7" strokeDasharray="3 3" />

          {/* Restricted NFZ indicator near center */}
          <circle
            cx="108"
            cy="104"
            r="14"
            fill="rgba(239,68,68,0.08)"
            stroke="rgba(239,68,68,0.45)"
            strokeWidth="0.8"
            strokeDasharray="2 2"
          />

          {/* Range Labels */}
          <text x="103" y="75" fill="rgba(148,163,184,0.6)" fontSize="6" fontFamily="JetBrains Mono, monospace">
            2.8km
          </text>
          <text x="103" y="47" fill="rgba(148,163,184,0.6)" fontSize="6" fontFamily="JetBrains Mono, monospace">
            5.6km
          </text>
          <text x="97" y="12" fill="rgba(34,211,238,0.8)" fontSize="6.5" fontFamily="JetBrains Mono, monospace">
            N
          </text>

          {/* Center Base Beacon */}
          <circle cx="100" cy="100" r="2.2" fill="#22D3EE" />

          {/* Drone Blips */}
          {drones.map((drone) => {
            const pos = toRadarPosition(drone.lat, drone.lon);
            const visual = getDroneMarkerVisual(drone);
            const isSelected = selectedDroneId === drone.id;
            const isThreat = drone.security === 'suspicious';

            return (
              <g
                key={drone.id}
                onClick={() => onSelectDrone?.(drone.id)}
                className="cursor-pointer"
              >
                <title>{`${drone.id} · ${drone.name} · ${visual.label} · ${pos.distanceKm.toFixed(1)} km`}</title>

                {(isThreat || isSelected) && (
                  <circle
                    cx={pos.x}
                    cy={pos.y}
                    r={isSelected ? 8.5 : 7}
                    fill="none"
                    stroke={isSelected ? '#22D3EE' : '#EF4444'}
                    strokeWidth={isSelected ? '1.3' : '0.9'}
                    opacity="0.85"
                  />
                )}

                <circle
                  cx={pos.x}
                  cy={pos.y}
                  r={isThreat ? 3.8 : 3.2}
                  fill={visual.color}
                  stroke="#040812"
                  strokeWidth="1"
                />

                {(isThreat || isSelected) && (
                  <text
                    x={pos.x + 6}
                    y={pos.y + 2}
                    fill={isThreat ? '#FECACA' : '#BAE6FD'}
                    fontSize="6.5"
                    fontWeight="600"
                    fontFamily="JetBrains Mono, monospace"
                  >
                    {drone.id.replace('DRN-', '')}
                  </text>
                )}
              </g>
            );
          })}
        </svg>
      </div>

      <div className="mt-3 flex w-full items-center justify-between px-1 font-mono text-[10px] text-slate-400">
        <span>RNG: {MAX_RANGE_KM} KM</span>
        <span className={isRunning ? 'text-green-400' : 'text-orange-400'}>
          {isRunning ? 'SWEEP ACTIVE' : 'SWEEP HOLD'}
        </span>
      </div>
    </div>
  );
}
