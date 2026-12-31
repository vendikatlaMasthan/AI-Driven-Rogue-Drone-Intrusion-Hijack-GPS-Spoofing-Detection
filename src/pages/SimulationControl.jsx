import { Link } from 'react-router-dom';
import {
  CheckCircle2,
  Radar,
  NavigationOff,
  Radio,
  WifiOff,
  RotateCcw,
  Pause,
  Play,
  Terminal,
  FlaskConical,
  ArrowUpRight,
  Crosshair,
  Zap,
  Repeat,
  Gauge,
} from 'lucide-react';
import { useDroneSOC } from '../context/DroneSOCContext';
import { SIMULATION_SCENARIOS } from '../data/sampleData';
import { formatTime } from '../utils/formatters';

const SCENARIO_ICONS = {
  normal: CheckCircle2,
  rogue: Radar,
  spoofing: NavigationOff,
  unauthorized: Radio,
  comm_failure: WifiOff,
  replay: Repeat,
  abnormal_speed: Gauge,
};

const EXTRA_LIVE_SCENARIOS = [
  ...[
    ["stealth", "GPS Stealth Drift", "DRN-003", "Accumulates 0.5 metres of position bias per second."],
    ["freeze", "GPS Freeze", "DRN-004", "Holds the GPS fix while the aircraft continues to move."],
    ["altitude", "GPS Altitude Spoof", "DRN-005", "Offsets GPS altitude by 40 metres while the barometer remains independent."],
  ].map(([key, label, targetDroneId, description]) => ({
    id: "gps_spoof_" + key, label, targetDroneId, description,
    accent: "orange", alertType: "GPS Spoofing", severity: "High",
  })),
  {
    id: 'replay',
    label: 'Replay Attack',
    description: 'Re-transmits a captured, valid HMAC-signed command with a stale sequence number.',
    accent: 'orange',
    targetDroneId: 'DRN-004',
    alertType: 'Replay Attack',
    severity: 'High',
  },
  {
    id: 'abnormal_speed',
    label: 'Abnormal Speed',
    description: 'Pushes drone velocity above its registered urban corridor limit (20 m/s).',
    accent: 'orange',
    targetDroneId: 'DRN-001',
    alertType: 'Abnormal Speed',
    severity: 'Medium',
  },
];

const SCENARIO_STYLES = {
  green: {
    card: 'border-green-500/30 hover:border-green-400/60 hover:shadow-glow-green',
    bar: 'bg-green-400/80',
    icon: 'bg-green-500/15 text-green-300 border-green-500/35',
    btn: 'border-green-500/45 bg-green-500/15 text-green-200 hover:bg-green-500/25',
    banner: 'border-green-500/40 bg-green-500/10 text-green-200',
  },
  red: {
    card: 'border-red-500/30 hover:border-red-400/60 hover:shadow-glow-red',
    bar: 'bg-red-500/85',
    icon: 'bg-red-500/15 text-red-300 border-red-500/35',
    btn: 'border-red-500/45 bg-red-500/15 text-red-200 hover:bg-red-500/25',
    banner: 'border-red-500/45 bg-red-500/10 text-red-200',
  },
  orange: {
    card: 'border-orange-500/30 hover:border-orange-400/60 hover:shadow-glow-orange',
    bar: 'bg-orange-400/80',
    icon: 'bg-orange-500/15 text-orange-300 border-orange-500/35',
    btn: 'border-orange-500/45 bg-orange-500/15 text-orange-200 hover:bg-orange-500/25',
    banner: 'border-orange-500/40 bg-orange-500/10 text-orange-200',
  },
};

export function SimulationControl() {
  const {
    simulation,
    metrics,
    eventLog,
    lastSimulationResult,
    isLiveBackend,
    toggleSimulation,
    triggerScenario,
    resetDemo,
  } = useDroneSOC();

  const replay = simulation.source === 'X500 replay';
  const descriptions = {
    rogue: 'One observation uses an unregistered test identity.',
    unauthorized: 'The controller allowlist receives an unlisted test ID.',
    spoofing: 'A position jump is applied to an analysis copy of one GPS reading.',
  };
  const scenariosList = simulation.source ? SIMULATION_SCENARIOS.filter(s => descriptions[s.id]).map(s => ({
     ...s, severity: s.id === 'rogue' ? 'Critical' : 'High', targetDroneId: s.id === 'rogue' ? 'PX4-UNKNOWN' : 'DRN-001', description: descriptions[s.id],
  })) : isLiveBackend
    ? [...SIMULATION_SCENARIOS, ...EXTRA_LIVE_SCENARIOS]
    : SIMULATION_SCENARIOS;

  const feedbackStyle = lastSimulationResult
    ? SCENARIO_STYLES[lastSimulationResult.accent] || SCENARIO_STYLES.orange
    : null;

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Control Deck Header */}
      <section className="soc-card hud-corners flex flex-wrap items-center justify-between gap-4 p-5">
        <div className="flex items-start gap-3.5">
          <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-lg border border-amber-500/40 bg-amber-500/15 text-amber-200">
            <FlaskConical className="h-5 w-5" aria-hidden="true" />
          </div>
          <div>
            <p className="soc-eyebrow">// Safe Local Injection Console</p>
            <h2 className="mt-1 text-base font-semibold text-white">
              {replay ? 'X500 flight events' : 'Dedicated Attack Simulation Control Panel'}
            </h2>
            <p className="mt-1 max-w-2xl text-xs text-slate-400">
              {replay ? 'Select a recorded event to pause the replay there. Selecting another event resets local triage edits.' : 'Run isolated software tests on telemetry copies. No radio transmissions or physical aircraft are involved.'}
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <button
            type="button"
            onClick={toggleSimulation}
            className={`soc-btn text-xs ${
              simulation.isRunning
                ? 'border-orange-500/45 bg-orange-500/10 text-orange-200 hover:bg-orange-500/20'
                : 'border-green-500/45 bg-green-500/15 text-green-200 hover:bg-green-500/25'
            }`}
          >
            {simulation.isRunning ? (
              <>
                <Pause className="h-3.5 w-3.5" aria-hidden="true" />
                Pause Telemetry
              </>
            ) : (
              <>
                <Play className="h-3.5 w-3.5" aria-hidden="true" />
                Resume Telemetry
              </>
            )}
          </button>

          <button
            type="button"
            onClick={resetDemo}
            className="soc-btn border-soc-border-bright bg-soc-panel text-xs text-slate-200 hover:border-cyan-500/45 hover:text-cyan-200"
          >
            <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
            Reset demo
          </button>
        </div>
      </section>

      {/* Instant Visual Feedback Banner after Simulation Click */}
      {lastSimulationResult && feedbackStyle && (
        <section
          role="status"
          aria-live="polite"
          className={`animate-fade-in flex flex-wrap items-center justify-between gap-4 rounded-xl border p-4 ${feedbackStyle.banner}`}
        >
          <div className="flex items-start gap-3">
            <Zap className="mt-0.5 h-5 w-5 shrink-0" aria-hidden="true" />
            <div>
              <p className="font-mono text-[11px] font-bold uppercase tracking-wider">
                Simulation Executed · {lastSimulationResult.alertId} ({lastSimulationResult.severity})
              </p>
              <p className="mt-0.5 text-xs opacity-90">{lastSimulationResult.summary}</p>
              <p className="mt-1 font-mono text-[10.5px] opacity-75">
                Injected at {formatTime(lastSimulationResult.timestamp)} · Target:{' '}
                {lastSimulationResult.droneId}
              </p>
            </div>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <Link
              to="/monitoring"
              className="soc-btn border-white/20 bg-soc-void/60 px-3 py-1.5 text-[11px] text-white hover:bg-soc-void"
            >
              <Crosshair className="h-3.5 w-3.5" aria-hidden="true" />
              View on Map
            </Link>
            <Link
              to={`/drones/${lastSimulationResult.droneId}`}
              className="soc-btn border-white/20 bg-soc-void/60 px-3 py-1.5 text-[11px] text-white hover:bg-soc-void"
            >
              Open {lastSimulationResult.droneId}
              <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
            </Link>
          </div>
        </section>
      )}

      {/* Scenario Cards */}
      <section aria-label="Simulation scenario triggers" className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
        {scenariosList.map((scenario) => {
          const Icon = SCENARIO_ICONS[scenario.id] || Radar;
          const style = SCENARIO_STYLES[scenario.accent] || SCENARIO_STYLES.orange;

          return (
            <div
              key={scenario.id}
              className={`soc-card flex flex-col justify-between overflow-hidden p-5 ${style.card}`}
            >
              <div className={`absolute inset-x-0 top-0 h-[2px] ${style.bar}`} aria-hidden="true" />
              <div>
                <div className="flex items-start justify-between gap-3">
                  <div
                    className={`flex h-10 w-10 items-center justify-center rounded-lg border ${style.icon}`}
                  >
                    <Icon className="h-5 w-5" aria-hidden="true" />
                  </div>
                  <span className="rounded border border-soc-border-bright bg-soc-void px-2 py-0.5 font-mono text-[10.5px] text-slate-300">
                    TARGET: {scenario.targetDroneId}
                  </span>
                </div>

                <h3 className="mt-4 text-base font-semibold text-white">{scenario.label}</h3>
                <p className="mt-1.5 text-xs leading-relaxed text-slate-400">
                  {scenario.description}
                </p>
                <p className="mt-3 font-mono text-[10.5px] text-slate-500">
                  Alert: {scenario.alertType} · Severity: {scenario.severity}
                </p>
              </div>

              <button
                type="button"
                onClick={() => triggerScenario(scenario.id)}
                className={`soc-btn mt-5 w-full text-xs ${style.btn}`}
              >
                {replay ? 'View' : 'Trigger'} {scenario.label}
              </button>
            </div>
          );
        })}

        {/* Live Counter Summary Card */}
        <div className="soc-card hud-corners flex flex-col justify-between p-5">
          <div>
            <p className="soc-eyebrow">{replay ? 'Recorded telemetry' : 'Live Telemetry'}</p>
            <h3 className="mt-1 text-sm font-semibold text-white">Current Demo State</h3>
            <div className="mt-4 grid grid-cols-2 gap-3 text-xs">
              <div className="rounded-lg border border-soc-border bg-soc-void/70 p-3">
                <p className="font-mono text-[10px] text-slate-400">ALERTS</p>
                <p className="mt-1 font-mono text-xl font-bold text-white">{metrics.totalAlerts}</p>
              </div>
              <div className="rounded-lg border border-soc-border bg-soc-void/70 p-3">
                <p className="font-mono text-[10px] text-slate-400">NEW</p>
                <p className="mt-1 font-mono text-xl font-bold text-red-300">{metrics.newAlerts}</p>
              </div>
              <div className="rounded-lg border border-soc-border bg-soc-void/70 p-3">
                <p className="font-mono text-[10px] text-slate-400">INTEGRITY</p>
                <p className="mt-1 font-mono text-xl font-bold text-cyan-300">
                  {metrics.healthScore}
                </p>
              </div>
              <div className="rounded-lg border border-soc-border bg-soc-void/70 p-3">
                <p className="font-mono text-[10px] text-slate-400">SUSPICIOUS</p>
                <p className="mt-1 font-mono text-xl font-bold text-orange-300">
                  {metrics.suspicious}
                </p>
              </div>
            </div>
          </div>
          <p className="mt-4 font-mono text-[10.5px] text-slate-500">
            Last change: {formatTime(simulation.lastUpdated)} · Ticks: {simulation.tickCount}
          </p>
        </div>
      </section>

      {/* Command Console Event Log */}
      <section className="soc-card overflow-hidden">
        <div className="flex items-center justify-between border-b border-soc-border px-5 py-3.5">
          <div className="flex items-center gap-2">
            <Terminal className="h-4 w-4 text-cyan-400" aria-hidden="true" />
            <h3 className="text-sm font-semibold text-white">Simulation Console Event Log</h3>
          </div>
          <span className="font-mono text-[10px] text-slate-500">{eventLog.length} ENTRIES</span>
        </div>
        <div className="max-h-72 divide-y divide-soc-border/60 overflow-y-auto bg-soc-void/40 font-mono">
          {eventLog.map((entry) => (
            <div key={entry.id} className="flex flex-wrap items-center justify-between gap-2 px-5 py-2.5 text-xs">
              <div className="flex flex-wrap items-center gap-3">
                <span className="text-[11px] text-slate-500">{formatTime(entry.timestamp)}</span>
                <span className="font-semibold text-cyan-300">[{entry.label}]</span>
                <span className="text-slate-300">{entry.detail}</span>
              </div>
              <span className="text-[10px] uppercase text-slate-500">{entry.id}</span>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
