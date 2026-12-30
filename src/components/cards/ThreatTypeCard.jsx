import { Link } from 'react-router-dom';
import {
  Radar,
  NavigationOff,
  Radio,
  Repeat,
  Gauge,
  WifiOff,
  AlertTriangle,
  ArrowUpRight,
  Fingerprint,
} from 'lucide-react';
import { SeverityBadge } from '../badges/SeverityBadge';
import { formatRelativeTime } from '../../utils/formatters';
import { formatEvidenceSummary } from '../../services/adapters';

const ICON_MAP = {
  'Rogue/Unknown Drone': Radar,
  'GPS Spoofing': NavigationOff,
  'Unauthorized Controller': Radio,
  'Replay Attack': Repeat,
  'Abnormal Speed': Gauge,
  'Communication Loss': WifiOff,
};

const BORDER_ACCENT = {
  red: 'border-red-500/30 hover:border-red-500/55 hover:shadow-glow-red',
  orange: 'border-orange-500/25 hover:border-orange-500/50 hover:shadow-glow-orange',
  blue: 'border-blue-500/25 hover:border-blue-500/50 hover:shadow-glow-blue',
};

const TOP_BAR = {
  red: 'bg-red-500/80',
  orange: 'bg-orange-400/80',
  blue: 'bg-blue-400/80',
};

const ICON_THEME = {
  red: 'bg-red-500/15 text-red-300 border-red-500/35',
  orange: 'bg-orange-500/15 text-orange-300 border-orange-500/35',
  blue: 'bg-blue-500/15 text-blue-300 border-blue-500/35',
};

export function ThreatTypeCard({ type, meta, count, openCount, latestAlert }) {
  const Icon = ICON_MAP[type] || AlertTriangle;
  const accent = meta?.accent || 'orange';
  const severity = latestAlert?.severity || meta?.defaultSeverity || 'Medium';

  return (
    <div
      className={`soc-card animate-fade-in flex h-full flex-col justify-between overflow-hidden p-5 ${
        BORDER_ACCENT[accent] || BORDER_ACCENT.orange
      }`}
    >
      <div className={`absolute inset-x-0 top-0 h-[2px] ${TOP_BAR[accent] || TOP_BAR.orange}`} aria-hidden="true" />

      <div>
        <div className="flex items-start justify-between gap-3">
          <div className="flex items-center gap-3">
            <div
              className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-lg border ${
                ICON_THEME[accent] || ICON_THEME.orange
              }`}
            >
              <Icon className="h-5 w-5" aria-hidden="true" />
            </div>
            <div>
              <h3 className="text-sm font-semibold text-white">{type}</h3>
              <div className="mt-1 flex items-center gap-1.5 font-mono text-[11px] text-slate-400">
                <AlertTriangle className="h-3 w-3 text-amber-400" aria-hidden="true" />
                <span>
                  <span className={openCount > 0 ? 'font-semibold text-red-300' : 'text-green-300'}>
                    {openCount} open
                  </span>{' '}
                  / {count} total
                </span>
              </div>
            </div>
          </div>
          <SeverityBadge severity={severity} />
        </div>

        <p className="mt-3 text-xs leading-relaxed text-slate-400">{meta?.description}</p>

        {/* Simulated Detection Indicators */}
        {meta?.indicators?.length > 0 && (
          <div className="mt-3.5">
            <div className="mb-1.5 flex items-center justify-between font-mono text-[10px] uppercase tracking-wider text-slate-500">
              <span>Rule Indicators (Sim)</span>
              <span className="text-cyan-400">Conf. {meta.simulatedConfidence}%</span>
            </div>
            <div className="flex flex-wrap gap-1.5">
              {meta.indicators.map((ind) => (
                <span
                  key={ind}
                  className="rounded border border-soc-border-bright bg-soc-base/80 px-2 py-0.5 font-mono text-[10px] text-slate-300"
                >
                  {ind}
                </span>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Latest Forensic Evidence Box */}
      <div className="mt-4 space-y-2.5 rounded-lg border border-soc-border bg-soc-void/70 p-3">
        <div className="flex items-center justify-between text-xs">
          <span className="font-mono text-[10px] uppercase tracking-wider text-slate-500">
            Latest Target
          </span>
          {latestAlert ? (
            <Link
              to={`/drones/${latestAlert.droneId}`}
              className="inline-flex items-center gap-1 font-mono text-xs font-semibold text-cyan-300 transition-colors hover:text-cyan-200"
            >
              {latestAlert.droneId}
              <ArrowUpRight className="h-3.5 w-3.5" aria-hidden="true" />
            </Link>
          ) : (
            <span className="font-mono text-xs text-slate-500">None</span>
          )}
        </div>

        {latestAlert?.evidence && (
          <div className="flex items-start gap-2 border-t border-soc-border pt-2">
            <Fingerprint className="mt-0.5 h-3.5 w-3.5 shrink-0 text-cyan-400" aria-hidden="true" />
            <p className="font-mono text-[10.5px] leading-relaxed text-slate-300">
              {formatEvidenceSummary(latestAlert.evidence)}
            </p>
          </div>
        )}

        <div className="flex items-center justify-between font-mono text-[10px] text-slate-500">
          <span>{latestAlert ? latestAlert.id : 'No incidents'}</span>
          <span>{latestAlert ? formatRelativeTime(latestAlert.timestamp) : '—'}</span>
        </div>
      </div>
    </div>
  );
}
