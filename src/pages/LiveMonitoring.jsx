import { useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Radio,
  Pause,
  Play,
  Route,
  Hexagon,
  ArrowUpRight,
  Battery,
  Gauge,
  Compass,
  Radar,
} from 'lucide-react';
import { useDroneSOC } from '../context/DroneSOCContext';
import { LiveDroneMap } from '../components/map/LiveDroneMap';
import { TelemetryTable } from '../components/tables/TelemetryTable';
import { TacticalRadar } from '../components/widgets/TacticalRadar';
import { SecurityBadge } from '../components/badges/SecurityBadge';
import { ConnectionBadge } from '../components/badges/ConnectionBadge';
import { formatCoord } from '../utils/formatters';

export function LiveMonitoring() {
  const { drones, flightPaths, metrics, simulation, toggleSimulation } = useDroneSOC();
  const [selectedDroneId, setSelectedDroneId] = useState('DRN-666');
  const [showPaths, setShowPaths] = useState(true);
  const [showGeofences, setShowGeofences] = useState(true);

  const selectedDrone = drones.find((d) => d.id === selectedDroneId) || drones[0];

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Tactical Control Strip */}
      <div className="soc-card flex flex-wrap items-center justify-between gap-3 px-4 py-3 text-xs">
        <div className="flex flex-wrap items-center gap-4">
          <span className="inline-flex items-center gap-2 font-mono font-medium text-slate-200">
            <Radio
              className={`h-4 w-4 ${simulation.isRunning ? 'text-green-400' : 'text-orange-400'}`}
              aria-hidden="true"
            />
            {simulation.isRunning ? 'TRACKING ACTIVE (2S TICK)' : 'TRACKING PAUSED'}
          </span>
          <span className="font-mono text-[11px] text-slate-400">
            REF: <span className="text-cyan-300">12.9716°N, 77.5946°E</span>
          </span>
          <span className="hidden font-mono text-[11px] text-slate-500 sm:inline">
            CYCLES: {simulation.tickCount}
          </span>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => setShowPaths((p) => !p)}
            aria-pressed={showPaths}
            className={`soc-btn py-1.5 text-[11px] ${
              showPaths
                ? 'border-cyan-500/45 bg-cyan-500/15 text-cyan-200'
                : 'border-soc-border bg-soc-panel text-slate-400 hover:text-slate-200'
            }`}
          >
            <Route className="h-3.5 w-3.5" aria-hidden="true" />
            Flight Paths
          </button>

          <button
            type="button"
            onClick={() => setShowGeofences((g) => !g)}
            aria-pressed={showGeofences}
            className={`soc-btn py-1.5 text-[11px] ${
              showGeofences
                ? 'border-red-500/40 bg-red-500/15 text-red-200'
                : 'border-soc-border bg-soc-panel text-slate-400 hover:text-slate-200'
            }`}
          >
            <Hexagon className="h-3.5 w-3.5" aria-hidden="true" />
            Geofences
          </button>

          <button
            type="button"
            onClick={toggleSimulation}
            className={`soc-btn py-1.5 text-[11px] ${
              simulation.isRunning
                ? 'border-orange-500/40 bg-orange-500/15 text-orange-200 hover:bg-orange-500/25'
                : 'border-green-500/45 bg-green-500/15 text-green-200 hover:bg-green-500/25'
            }`}
          >
            {simulation.isRunning ? (
              <>
                <Pause className="h-3.5 w-3.5" aria-hidden="true" />
                Pause
              </>
            ) : (
              <>
                <Play className="h-3.5 w-3.5" aria-hidden="true" />
                Resume
              </>
            )}
          </button>
        </div>
      </div>

      {/* Main Map + Live Telemetry Side Panel */}
      <section className="grid grid-cols-1 gap-4 xl:grid-cols-12">
        {/* Large Interactive Tactical Map */}
        <div className="soc-card hud-corners p-3 sm:p-4 xl:col-span-8">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2 px-1">
            <div>
              <p className="soc-eyebrow">// Tactical Airspace Overlay</p>
              <h2 className="mt-0.5 text-sm font-semibold text-white">
                {simulation.source ? 'PX4 · ' + simulation.source + ' · Altitude MSL' : 'Bengaluru Live Geofence & Track Map'}
              </h2>
            </div>
            <div className="flex items-center gap-2 font-mono text-[10.5px]">
              <span className="rounded border border-cyan-500/30 bg-cyan-500/10 px-2 py-0.5 text-cyan-200">
                {metrics.normal} SAFE
              </span>
              <span className="rounded border border-red-500/40 bg-red-500/15 px-2 py-0.5 text-red-200">
                {metrics.suspicious} THREAT
              </span>
            </div>
          </div>

          <LiveDroneMap
            drones={drones}
            flightPaths={flightPaths}
            showPaths={showPaths}
            showGeofences={showGeofences}
            selectedDroneId={selectedDroneId}
            onSelectDrone={setSelectedDroneId}
            height={520}
          />
        </div>

        {/* Side Panel: Locked Target + Tactical Radar */}
        <aside className="flex flex-col gap-4 xl:col-span-4">
          {/* Locked Target Telemetry Card */}
          {selectedDrone && (
            <div
              className={`soc-card hud-corners p-4 ${
                selectedDrone.security === 'suspicious'
                  ? 'hud-corners-red border-red-500/40'
                  : 'border-cyan-500/30'
              }`}
            >
              <div className="flex items-start justify-between gap-2">
                <div>
                  <p className="soc-eyebrow">Target Lock</p>
                  <div className="mt-1 flex items-center gap-2">
                    <h3 className="font-mono text-lg font-bold text-white">{selectedDrone.id}</h3>
                    {!selectedDrone.registered && (
                      <span className="rounded border border-red-500/45 bg-red-500/20 px-1.5 py-0.5 font-mono text-[9.5px] font-semibold uppercase text-red-200">
                        Rogue
                      </span>
                    )}
                  </div>
                  <p className="text-xs text-slate-400">
                    {selectedDrone.name} · {selectedDrone.zone}
                  </p>
                </div>
                <Link
                  to={`/drones/${selectedDrone.id}`}
                  className="soc-btn border-cyan-500/40 bg-cyan-500/15 px-2.5 py-1.5 text-[11px] text-cyan-200 hover:bg-cyan-500/25"
                >
                  Dossier
                  <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
                </Link>
              </div>

              <div className="mt-3 flex flex-wrap gap-2">
                <ConnectionBadge connection={selectedDrone.connection} />
                <SecurityBadge security={selectedDrone.security} />
              </div>

              <div className="mt-3 grid grid-cols-3 gap-2 font-mono text-xs">
                <div className="rounded-lg border border-soc-border bg-soc-void/70 p-2.5">
                  <span className="flex items-center gap-1 text-[9.5px] text-slate-500">
                    <Compass className="h-3 w-3 text-blue-400" aria-hidden="true" /> ALT
                  </span>
                  <p className="mt-1 font-semibold text-white">
                    {selectedDrone.altitude_m.toFixed(0)} m
                  </p>
                </div>
                <div className="rounded-lg border border-soc-border bg-soc-void/70 p-2.5">
                  <span className="flex items-center gap-1 text-[9.5px] text-slate-500">
                    <Gauge className="h-3 w-3 text-cyan-400" aria-hidden="true" /> SPD
                  </span>
                  <p className="mt-1 font-semibold text-white">
                    {selectedDrone.speed_mps.toFixed(1)}
                  </p>
                </div>
                <div className="rounded-lg border border-soc-border bg-soc-void/70 p-2.5">
                  <span className="flex items-center gap-1 text-[9.5px] text-slate-500">
                    <Battery className="h-3 w-3 text-green-400" aria-hidden="true" /> BAT
                  </span>
                  <p className="mt-1 font-semibold text-white">
                    {Math.round(selectedDrone.battery_pct)}%
                  </p>
                </div>
              </div>

              <p className="mt-2.5 font-mono text-[10.5px] text-slate-400">
                POS: <span className="text-slate-200">{formatCoord(selectedDrone.lat)}, {formatCoord(selectedDrone.lon)}</span> · CTRL: <span className="text-cyan-300">{selectedDrone.controller}</span>
              </p>
            </div>
          )}

          {/* Radar-Style Visualization */}
          <div className="soc-card flex flex-1 flex-col p-4">
            <div className="mb-3 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Radar className="h-4 w-4 text-cyan-400" aria-hidden="true" />
                <h3 className="text-xs font-semibold uppercase tracking-wider text-white">
                  Short-Range Radar Scope
                </h3>
              </div>
              <span className="font-mono text-[10px] text-slate-500">SIM</span>
            </div>

            <TacticalRadar
              drones={drones}
              isRunning={simulation.isRunning}
              selectedDroneId={selectedDroneId}
              onSelectDrone={setSelectedDroneId}
            />

            {/* Quick Track Selector Chips */}
            <div className="mt-4 flex flex-wrap gap-1.5 border-t border-soc-border pt-3">
              {drones.map((drone) => {
                const isSelected = drone.id === selectedDroneId;
                const isThreat = drone.security === 'suspicious';
                return (
                  <button
                    key={drone.id}
                    type="button"
                    onClick={() => setSelectedDroneId(drone.id)}
                    className={`rounded border px-2 py-1 font-mono text-[10px] font-semibold transition-colors ${
                      isSelected
                        ? 'border-cyan-400 bg-cyan-500/20 text-white'
                        : isThreat
                          ? 'border-red-500/40 bg-red-500/10 text-red-300 hover:bg-red-500/20'
                          : 'border-soc-border bg-soc-void/60 text-slate-400 hover:border-soc-border-bright hover:text-slate-200'
                    }`}
                  >
                    {drone.id.replace('DRN-', '')}
                  </button>
                );
              })}
            </div>
          </div>
        </aside>
      </section>

      {/* Full Telemetry Table */}
      <section className="soc-card overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-soc-border px-5 py-4">
          <div>
            <p className="soc-eyebrow">Data Link Matrix</p>
            <h3 className="mt-0.5 text-sm font-semibold text-white">Live Telemetry Feed</h3>
          </div>
          <span className="font-mono text-xs text-slate-400">
            Click any row to open full security dossier
          </span>
        </div>
        <TelemetryTable drones={drones} />
      </section>
    </div>
  );
}
