import { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  MapContainer,
  TileLayer,
  Marker,
  Tooltip,
  Circle,
  Polyline,
  useMap,
} from 'react-leaflet';
import L from 'leaflet';
import { WifiOff } from 'lucide-react';
import { BENGALURU_CENTER, GEOFENCES } from '../../data/sampleData';
import { getDroneMarkerVisual } from '../../utils/formatters';

function createDroneIcon(drone, showLabel = true, isSelected = false) {
  const visual = getDroneMarkerVisual(drone);
  const pulseClass = visual.pulse ? 'drone-pin-pulse' : '';
  const isThreat = drone.security === 'suspicious';
  const ringStyle = `background:${visual.color};`;
  const coreStyle = `background:${visual.color}; box-shadow:0 0 12px ${visual.color};`;
  const selectedRing = isSelected ? '<span class="drone-pin-selected"></span>' : '';
  const tagHtml = showLabel
    ? `<span class="drone-label-tag ${isThreat ? 'drone-label-tag--threat' : ''}">${drone.id}</span>`
    : '';

  return L.divIcon({
    className: 'drone-marker-wrapper',
    html: `
      <div class="drone-pin" aria-label="${drone.id} ${visual.label}">
        <span class="drone-pin-ring ${pulseClass}" style="${ringStyle}"></span>
        ${selectedRing}
        <span class="drone-pin-core ${isThreat ? 'drone-pin-core--threat' : ''}" style="${coreStyle}"></span>
        ${tagHtml}
      </div>
    `,
    iconSize: [34, 34],
    iconAnchor: [17, 17],
  });
}

function MapResizeHandler({ center, zoom, focusKey }) {
  const map = useMap();

  useEffect(() => {
    const container = map.getContainer();
    const invalidate = () => {
      map.invalidateSize({ animate: false });
    };

    const timeoutId = window.setTimeout(invalidate, 150);

    let observer;
    if (typeof ResizeObserver !== 'undefined' && container) {
      observer = new ResizeObserver(invalidate);
      observer.observe(container);
    }
    window.addEventListener('resize', invalidate);

    return () => {
      window.clearTimeout(timeoutId);
      window.removeEventListener('resize', invalidate);
      if (observer) observer.disconnect();
    };
  }, [map]);

  useEffect(() => {
    if (focusKey && center && typeof zoom === 'number') {
      map.setView(center, zoom, { animate: true, duration: 0.45 });
    }
    // Re-center only when the focused drone ID changes so manual panning isn't interrupted by 2 s ticks
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [map, focusKey, zoom]);

  return null;
}

export function LiveDroneMap({
  drones,
  flightPaths = {},
  showPaths = true,
  showGeofences = true,
  height = 480,
  center = BENGALURU_CENTER,
  zoom = 12,
  interactiveNavigation = true,
  selectedDroneId = null,
  onSelectDrone = null,
}) {
  const navigate = useNavigate();
  const [tilesOffline, setTilesOffline] = useState(false);
  const errorCountRef = useRef(0);

  const handleTileError = () => {
    errorCountRef.current += 1;
    if (errorCountRef.current >= 2 && !tilesOffline) {
      setTilesOffline(true);
    }
  };

  const handleTileLoad = () => {
    errorCountRef.current = 0;
    if (tilesOffline) {
      setTilesOffline(false);
    }
  };

  if (drones[0]?.zone === 'PX4 lab') {
    if (!drones.some(d => d.id === selectedDroneId)) selectedDroneId = drones[0].id;
    showGeofences = false;
    zoom = 17;
  }
  const activeCenter = selectedDroneId
    ? (() => {
        const match = drones.find((d) => d.id === selectedDroneId);
        return match ? [match.lat, match.lon] : center;
      })()
    : center;

  return (
    <div
      className="soc-map-grid relative overflow-hidden rounded-xl border border-soc-border"
      style={{ height }}
    >
      <MapContainer
        center={activeCenter}
        zoom={zoom}
        scrollWheelZoom={true}
        className="h-full w-full"
        style={{ background: 'transparent' }}
      >
        <MapResizeHandler
          center={selectedDroneId ? activeCenter : null}
          zoom={zoom}
          focusKey={selectedDroneId}
        />

        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
          eventHandlers={{
            tileerror: handleTileError,
            tileload: handleTileLoad,
          }}
        />

        {/* Multi-Layered Geofence Boundaries */}
        {showGeofences &&
          GEOFENCES.map((zone) => (
            <Circle
              key={zone.id}
              center={zone.center}
              radius={zone.radius}
              pathOptions={{
                color: zone.color,
                fillColor: zone.color,
                fillOpacity: zone.fillOpacity,
                weight: zone.type === 'Restricted' ? 1.8 : 1.1,
                dashArray: zone.dashArray,
              }}
            >
              <Tooltip sticky direction="top" opacity={0.95}>
                <div className="font-mono text-[10px]">
                  <span className="font-semibold text-white">{zone.id}</span> · {zone.name} ({zone.type})
                </div>
              </Tooltip>
            </Circle>
          ))}

        {/* Drone Flight Path Breadcrumbs */}
        {showPaths &&
          drones.map((drone) => {
            const path = flightPaths[drone.id];
            if (!path || path.length < 2) return null;
            const visual = getDroneMarkerVisual(drone);
            return (
              <Polyline
                key={`path-${drone.id}`}
                positions={path}
                pathOptions={{
                  color: visual.color,
                  weight: selectedDroneId === drone.id ? 2.6 : 1.6,
                  opacity: selectedDroneId === drone.id ? 0.9 : 0.5,
                  dashArray: drone.security === 'suspicious' ? '5 4' : '2 5',
                }}
              />
            );
          })}

        {/* Tactical Drone Markers */}
        {drones.map((drone) => {
          const visual = getDroneMarkerVisual(drone);
          const isSelected = selectedDroneId === drone.id;
          return (
            <Marker
              key={drone.id}
              position={[drone.lat, drone.lon]}
              icon={createDroneIcon(drone, true, isSelected)}
              eventHandlers={{
                click: () => {
                  if (onSelectDrone) {
                    onSelectDrone(drone.id);
                  } else if (interactiveNavigation) {
                    navigate(`/drones/${drone.id}`);
                  }
                },
              }}
            >
              <Tooltip direction="top" offset={[0, -16]} opacity={0.98}>
                <div className="min-w-[168px] font-sans text-xs">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-mono font-bold text-white">{drone.id}</span>
                    <span
                      className="rounded px-1.5 py-0.5 font-mono text-[9.5px] font-semibold uppercase text-white"
                      style={{ backgroundColor: visual.color }}
                    >
                      {visual.label}
                    </span>
                  </div>
                  <p className="mt-0.5 text-[11px] font-medium text-slate-300">{drone.name}</p>
                  <div className="mt-1.5 grid grid-cols-2 gap-x-3 gap-y-0.5 border-t border-soc-border pt-1.5 font-mono text-[10px] text-slate-300">
                    <span>ALT {drone.altitude_m.toFixed(0)}m</span>
                    <span>SPD {drone.speed_mps.toFixed(1)} m/s</span>
                    <span>BAT {Math.round(drone.battery_pct)}%</span>
                    <span>{drone.registered ? 'REG' : 'UNREG'}</span>
                  </div>
                  <p className="mt-1 font-mono text-[9.5px] text-cyan-300">
                    {onSelectDrone ? 'Click to lock in side panel' : interactiveNavigation ? 'Click for dossier →' : 'Position Lock'}
                  </p>
                </div>
              </Tooltip>
            </Marker>
          );
        })}
      </MapContainer>

      {/* Offline Map Fallback Banner */}
      {tilesOffline && (
        <div className="pointer-events-none absolute inset-x-0 top-3 z-[400] flex justify-center px-3">
          <div className="inline-flex items-center gap-2 rounded-full border border-orange-500/45 bg-soc-panel/95 px-3 py-1.5 text-[11px] font-medium text-orange-200 shadow-lg backdrop-blur-sm">
            <WifiOff className="h-3.5 w-3.5" aria-hidden="true" />
            Offline tactical grid — OSM tiles unavailable
          </div>
        </div>
      )}

      {/* Map Tactical Legend */}
      <div className="pointer-events-none absolute bottom-3 left-3 z-[400] flex flex-wrap items-center gap-3 rounded-lg border border-soc-border-bright bg-soc-void/90 px-3 py-1.5 font-mono text-[10px] text-slate-300 backdrop-blur-sm">
        <span className="inline-flex items-center gap-1.5">
          <span className="h-2.5 w-2.5 rounded-full bg-soc-cyan" />
          Normal
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="h-2.5 w-2.5 rounded-full bg-soc-orange" />
          Weak
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="h-2.5 w-2.5 rotate-45 rounded-[2px] bg-soc-red" />
          Suspicious
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="h-2.5 w-2.5 rounded-full bg-slate-500" />
          Lost/Idle
        </span>
        {showGeofences && (
          <span className="hidden items-center gap-1.5 border-l border-soc-border-bright pl-3 sm:inline-flex">
            <span className="h-2.5 w-2.5 rounded-full border border-dashed border-red-400" />
            NFZ
          </span>
        )}
      </div>
    </div>
  );
}
