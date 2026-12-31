import { Menu, Pause, Play, FlaskConical, ShieldAlert, Radio } from 'lucide-react';
import { Link } from 'react-router-dom';
import { useDroneSOC } from '../../context/DroneSOCContext';
import { formatTime } from '../../utils/formatters';

export function Topbar({ onOpenMenu, pageTitle, pageSubtitle, sectorCode }) {
  const { simulation, toggleSimulation, metrics, isLiveBackend } = useDroneSOC();

  return (
    <header className="sticky top-0 z-30 flex h-16 items-center justify-between gap-4 border-b border-soc-border bg-soc-void/90 px-4 backdrop-blur-md lg:px-6">
      <div className="flex min-w-0 items-center gap-3">
        <button
          type="button"
          onClick={onOpenMenu}
          className="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-soc-border bg-soc-panel text-slate-300 transition-colors hover:border-soc-border-bright hover:text-white lg:hidden"
          aria-label="Open navigation menu"
        >
          <Menu className="h-5 w-5" />
        </button>

        <div className="min-w-0">
          <div className="flex items-center gap-2">
            {sectorCode && (
              <span className="hidden rounded border border-cyan-500/30 bg-cyan-500/10 px-1.5 py-0.5 font-mono text-[10px] font-semibold tracking-wider text-cyan-300 sm:inline-block">
                {sectorCode}
              </span>
            )}
            <h1 className="truncate text-sm font-semibold tracking-wide text-white sm:text-base">
              {pageTitle}
            </h1>
          </div>
          {pageSubtitle && (
            <p className="hidden truncate text-[11px] text-slate-400 sm:block">{pageSubtitle}</p>
          )}
        </div>
      </div>

      <div className="flex shrink-0 items-center gap-2 sm:gap-2.5">
        {/* Live Backend / Demo Mode Indicator */}
        <span
          className={`hidden items-center gap-1.5 rounded-full border px-2.5 py-1 text-[10.5px] font-semibold tracking-wide md:inline-flex ${
            isLiveBackend
              ? 'border-green-500/40 bg-green-500/15 text-green-200'
              : 'border-orange-500/40 bg-orange-500/10 text-orange-200'
          }`}
        >
          {isLiveBackend ? (
            <>
              <span className="relative flex h-2 w-2">
                <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-green-400 opacity-75" />
                <span className="relative inline-flex h-2 w-2 rounded-full bg-green-400" />
              </span>
              <Radio className="h-3 w-3" aria-hidden="true" />
              Live backend
            </>
          ) : (
            <>
              <FlaskConical className="h-3 w-3" aria-hidden="true" />
              {simulation.source === 'X500 replay' ? 'X500 replay' : 'Demo mode'}
            </>
          )}
        </span>

        {/* Live Telemetry Clock */}
        <div
          className="hidden items-center gap-2 rounded-lg border border-soc-border bg-soc-panel px-2.5 py-1.5 text-xs xl:flex"
          aria-live="polite"
        >
          <span className="relative flex h-2 w-2">
            {simulation.isRunning && (
              <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-green-400 opacity-75" />
            )}
            <span
              className={`relative inline-flex h-2 w-2 rounded-full ${
                simulation.isRunning ? 'bg-green-400' : 'bg-orange-400'
              }`}
            />
          </span>
          <span className="font-mono text-[10.5px] font-semibold tracking-wider text-slate-200">
            {simulation.isRunning ? (simulation.source === 'X500 replay' ? 'REPLAY' : 'LIVE') : 'HOLD'}
          </span>
          <span className="h-3 w-px bg-soc-border-bright" aria-hidden="true" />
          <span className="font-mono text-[11px] tabular-nums text-cyan-300">
            {formatTime(simulation.lastUpdated)}
          </span>
        </div>

        {/* Critical Alert Jump */}
        {metrics.criticalAlerts > 0 && (
          <Link
            to="/alerts"
            className="hidden items-center gap-1.5 rounded-lg border border-red-500/40 bg-red-500/15 px-2.5 py-1.5 font-mono text-[11px] font-semibold text-red-200 transition-colors hover:bg-red-500/25 sm:inline-flex"
          >
            <ShieldAlert className="h-3.5 w-3.5 animate-pulse text-red-400" aria-hidden="true" />
            {metrics.criticalAlerts} CRIT
          </Link>
        )}

        {/* Pause / Resume Toggle */}
        <button
          type="button"
          onClick={toggleSimulation}
          aria-label={simulation.isRunning ? 'Pause telemetry simulation' : 'Resume telemetry simulation'}
          className={`soc-btn py-1.5 text-xs ${
            simulation.isRunning
              ? 'border-soc-border-bright bg-soc-panel text-slate-200 hover:border-orange-500/45 hover:text-orange-200'
              : 'border-green-500/45 bg-green-500/15 text-green-200 hover:bg-green-500/25'
          }`}
        >
          {simulation.isRunning ? (
            <>
              <Pause className="h-3.5 w-3.5" aria-hidden="true" />
              <span className="hidden sm:inline">Pause</span>
            </>
          ) : (
            <>
              <Play className="h-3.5 w-3.5" aria-hidden="true" />
              <span className="hidden sm:inline">Resume</span>
            </>
          )}
        </button>
      </div>
    </header>
  );
}
