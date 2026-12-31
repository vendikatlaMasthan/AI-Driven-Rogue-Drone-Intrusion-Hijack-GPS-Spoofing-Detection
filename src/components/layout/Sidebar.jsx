import { NavLink } from 'react-router-dom';
import {
  LayoutDashboard,
  Crosshair,
  ShieldAlert,
  BellRing,
  Sliders,
  FileBarChart2,
  Radar,
  X,
  FlaskConical,
  Radio,
} from 'lucide-react';
import { useDroneSOC } from '../../context/DroneSOCContext';

const NAV_ITEMS = [
  { to: '/', label: 'Command Home', sub: 'Overview', icon: LayoutDashboard, end: true },
  { to: '/monitoring', label: 'Live Monitoring', sub: 'Map & Radar', icon: Crosshair },
  { to: '/threats', label: 'Threat Detection', sub: '6 Vectors', icon: ShieldAlert },
  { to: '/alerts', label: 'Alerts & Incidents', sub: 'Triage', icon: BellRing, showBadge: true },
  { to: '/simulation', label: 'Simulation Deck', sub: 'Attack Sim', icon: Sliders },
  { to: '/reports', label: 'Reports & Export', sub: 'Analytics', icon: FileBarChart2 },
];

const LEVEL_BADGE = {
  red: 'border-red-500/45 bg-red-500/15 text-red-300',
  orange: 'border-orange-500/45 bg-orange-500/15 text-orange-300',
  cyan: 'border-cyan-500/40 bg-cyan-500/15 text-cyan-200',
  green: 'border-green-500/40 bg-green-500/15 text-green-300',
};

export function Sidebar({ isOpen, onClose }) {
  const { metrics, isLiveBackend, simulation } = useDroneSOC();

  return (
    <>
      {isOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/70 backdrop-blur-[2px] lg:hidden"
          onClick={onClose}
          aria-hidden="true"
        />
      )}

      <aside
        className={`fixed inset-y-0 left-0 z-50 flex w-[264px] shrink-0 flex-col border-r border-soc-border bg-soc-void/95 backdrop-blur-md transition-transform duration-200 ease-out lg:static lg:translate-x-0 ${
          isOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
        aria-label="Primary navigation"
      >
        {/* Brand Identity */}
        <div className="flex h-16 items-center justify-between border-b border-soc-border px-4">
          <NavLink to="/" onClick={onClose} className="flex items-center gap-3">
            <div className="relative flex h-9 w-9 items-center justify-center rounded-lg border border-cyan-500/45 bg-cyan-500/10 text-cyan-300 shadow-glow-cyan">
              <Radar className="h-5 w-5" aria-hidden="true" />
              <span className="absolute -right-0.5 -top-0.5 h-2 w-2 rounded-full bg-green-400 ring-2 ring-soc-void" />
            </div>
            <div>
              <div className="flex items-center gap-1.5">
                <p className="text-sm font-bold tracking-wider text-white">DRONE<span className="text-cyan-400">SOC</span></p>
              </div>
              <p className="font-mono text-[9px] uppercase tracking-[0.22em] text-slate-400">
                Airspace Defense
              </p>
            </div>
          </NavLink>

          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-400 transition-colors hover:bg-soc-elevated hover:text-white lg:hidden"
            aria-label="Close navigation menu"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        {/* Threat Posture Mini Strip */}
        <div className="border-b border-soc-border px-3 py-3">
          <div className={`flex items-center justify-between rounded-lg border px-3 py-2 ${LEVEL_BADGE[metrics.threatLevel.tone]}`}>
            <div>
              <p className="font-mono text-[9px] uppercase tracking-[0.18em] opacity-80">Threat Posture</p>
              <p className="font-mono text-xs font-bold tracking-wider">{metrics.threatLevel.label}</p>
            </div>
            <span className="font-mono text-[10px] font-semibold opacity-90">{metrics.threatLevel.code}</span>
          </div>
        </div>

        {/* Navigation Links */}
        <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-4">
          <p className="mb-2.5 px-3 font-mono text-[10px] font-semibold uppercase tracking-[0.2em] text-slate-500">
            Command Modules
          </p>
          {NAV_ITEMS.map(({ to, label, sub, icon: Icon, end, showBadge }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              onClick={onClose}
              className={({ isActive }) =>
                `group relative flex items-center justify-between rounded-lg border px-3 py-2.5 text-sm font-medium transition-all duration-150 ${
                  isActive
                    ? 'border-cyan-500/35 bg-gradient-to-r from-cyan-500/15 to-blue-500/5 text-white shadow-glow-cyan'
                    : 'border-transparent text-slate-300 hover:border-soc-border hover:bg-soc-panel hover:text-white'
                }`
              }
            >
              {({ isActive }) => (
                <>
                  {isActive && (
                    <span
                      className="absolute inset-y-1.5 -left-[13px] w-[3px] rounded-r bg-cyan-400 shadow-[0_0_10px_#22D3EE]"
                      aria-hidden="true"
                    />
                  )}
                  <span className="flex items-center gap-3">
                    <div
                      className={`flex h-7 w-7 items-center justify-center rounded-md border transition-colors ${
                        isActive
                          ? 'border-cyan-500/40 bg-cyan-500/15 text-cyan-300'
                          : 'border-soc-border bg-soc-panel text-slate-400 group-hover:border-soc-border-bright group-hover:text-slate-200'
                      }`}
                    >
                      <Icon className="h-3.5 w-3.5" aria-hidden="true" />
                    </div>
                    <span className="leading-tight">
                      <span className="block text-[13px]">{label}</span>
                      <span className="block font-mono text-[9.5px] uppercase tracking-wider text-slate-500">
                        {sub}
                      </span>
                    </span>
                  </span>
                  {showBadge && metrics.newAlerts > 0 && (
                    <span className="inline-flex min-w-[20px] items-center justify-center rounded-full border border-red-500/45 bg-red-500/20 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-red-200">
                      {metrics.newAlerts}
                    </span>
                  )}
                </>
              )}
            </NavLink>
          ))}
        </nav>

        {/* System Status & Disclaimer Footer */}
        <div className="space-y-2.5 border-t border-soc-border p-3">
          <div className="flex items-center justify-between rounded-lg border border-soc-border bg-soc-panel/80 px-3 py-2 text-[11px]">
            <span className="inline-flex items-center gap-1.5 text-slate-400">
              <Radio className="h-3.5 w-3.5 text-cyan-400" aria-hidden="true" />
              Sector
            </span>
            <span className="font-mono font-medium text-slate-200">{simulation.source === 'X500 replay' ? 'X500 · 47.40°N' : 'BLR · 12.97°N'}</span>
          </div>

          <div
            className={`rounded-lg border p-3 ${
              isLiveBackend
                ? 'border-green-500/35 bg-green-500/10'
                : 'border-orange-500/35 bg-orange-500/10'
            }`}
          >
            <div
              className={`flex items-center gap-2 text-xs font-semibold ${
                isLiveBackend ? 'text-green-200' : 'text-orange-200'
              }`}
            >
              {isLiveBackend ? (
                <span className="relative flex h-2.5 w-2.5 shrink-0">
                  <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-green-400 opacity-75" />
                  <span className="relative inline-flex h-2.5 w-2.5 rounded-full bg-green-400" />
                </span>
              ) : (
                <FlaskConical className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
              )}
              {isLiveBackend ? 'Live backend' : simulation.source === 'X500 replay' ? 'X500 replay' : 'Demo mode'}
            </div>
            <p
              className={`mt-1 text-[10.5px] leading-snug ${
                isLiveBackend ? 'text-green-100/75' : 'text-orange-100/75'
              }`}
            >
              {isLiveBackend
                ? 'Streaming live telemetry, SQLite alerts & Isolation Forest scores via FastAPI WS.'
                : simulation.source === 'X500 replay' ? 'Recorded Gazebo flight · Open Simulation to inspect the three tests.' : 'Backend unreachable. Showing local simulated sample data.'}
            </p>
          </div>
        </div>
      </aside>
    </>
  );
}
