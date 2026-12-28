import { Link } from 'react-router-dom';
import { ShieldAlert, AlertTriangle, CheckCircle2, Info, ArrowUpRight } from 'lucide-react';
import { formatRelativeTime, formatTime } from '../../utils/formatters';

function getToneMeta(tone) {
  switch (tone) {
    case 'Critical':
    case 'red':
      return {
        dot: 'bg-red-400 shadow-[0_0_8px_rgba(239,68,68,0.65)]',
        icon: ShieldAlert,
        iconColor: 'text-red-300',
      };
    case 'High':
    case 'Medium':
    case 'orange':
      return {
        dot: 'bg-orange-400',
        icon: AlertTriangle,
        iconColor: 'text-orange-300',
      };
    case 'Resolved':
    case 'green':
      return {
        dot: 'bg-green-400',
        icon: CheckCircle2,
        iconColor: 'text-green-300',
      };
    default:
      return {
        dot: 'bg-cyan-400',
        icon: Info,
        iconColor: 'text-cyan-300',
      };
  }
}

export function ActivityTimeline({ items = [], maxItems = 6 }) {
  const visible = items.slice(0, maxItems);

  if (!visible.length) {
    return (
      <p className="py-6 text-center text-xs text-slate-500">No recent activity recorded.</p>
    );
  }

  return (
    <ol className="relative space-y-4 border-l border-soc-border pl-5">
      {visible.map((item) => {
        const meta = getToneMeta(item.tone);
        return (
          <li key={item.id} className="relative">
            <span
              className={`absolute -left-[25px] top-1.5 h-2.5 w-2.5 rounded-full ring-4 ring-soc-card ${meta.dot}`}
              aria-hidden="true"
            />
            <div className="flex items-start justify-between gap-2">
              <div className="min-w-0">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="text-xs font-semibold text-white">{item.title}</span>
                  {item.droneId && (
                    <Link
                      to={`/drones/${item.droneId}`}
                      className="inline-flex items-center gap-0.5 rounded border border-soc-border-bright bg-soc-base px-1.5 py-0.5 font-mono text-[10px] font-semibold text-cyan-300 hover:border-cyan-500/40"
                    >
                      {item.droneId}
                      <ArrowUpRight className="h-2.5 w-2.5" aria-hidden="true" />
                    </Link>
                  )}
                </div>
                <p className="mt-0.5 line-clamp-2 text-[11px] leading-relaxed text-slate-400">
                  {item.detail}
                </p>
              </div>
              <div className="shrink-0 text-right font-mono text-[10px] text-slate-500">
                <p>{formatTime(item.timestamp)}</p>
                <p className="text-[9px] text-slate-600">{formatRelativeTime(item.timestamp)}</p>
              </div>
            </div>
          </li>
        );
      })}
    </ol>
  );
}
