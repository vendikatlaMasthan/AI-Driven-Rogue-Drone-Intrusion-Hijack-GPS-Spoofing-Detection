import { Link } from 'react-router-dom';
import { Check, CheckCheck, ShieldCheck } from 'lucide-react';
import { SeverityBadge } from '../badges/SeverityBadge';
import { StatusBadge } from '../badges/StatusBadge';
import { formatRelativeTime, formatTime } from '../../utils/formatters';

export function AlertsTable({
  alerts,
  onAcknowledge,
  onResolve,
  compact = false,
  emptyTitle = 'No alerts match the selected filters',
  emptyDescription = 'Try clearing your severity or status filters, or trigger a simulated incident from the Simulation Control Panel.',
}) {
  if (!alerts.length) {
    return (
      <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-soc-border-bright bg-soc-base/50 px-6 py-12 text-center">
        <div className="flex h-11 w-11 items-center justify-center rounded-full border border-cyan-500/30 bg-cyan-500/10 text-cyan-300">
          <ShieldCheck className="h-5 w-5" aria-hidden="true" />
        </div>
        <h3 className="mt-3 text-sm font-semibold text-white">{emptyTitle}</h3>
        <p className="mt-1 max-w-md text-xs text-slate-400">{emptyDescription}</p>
      </div>
    );
  }

  return (
    <div className="overflow-x-auto">
      <table className={`w-full border-collapse text-left text-sm ${compact ? 'min-w-[560px]' : 'min-w-[820px]'}`}>
        <thead>
          <tr className="border-b border-soc-border text-[11px] font-semibold uppercase tracking-wider text-slate-400">
            <th className="px-4 py-3">Alert / Type</th>
            <th className="px-4 py-3">Drone</th>
            <th className="px-4 py-3">Severity</th>
            <th className="px-4 py-3">Status</th>
            <th className="px-4 py-3">Timestamp</th>
            {!compact && <th className="px-4 py-3 text-right">Actions</th>}
          </tr>
        </thead>
        <tbody className="divide-y divide-soc-border/60">
          {alerts.map((alert) => (
            <tr
              key={alert.id}
              className="align-top transition-colors hover:bg-soc-elevated/55"
            >
              <td className="px-4 py-3">
                <div className="flex items-center gap-2">
                  <span className="font-mono text-xs font-semibold text-cyan-300">{alert.id}</span>
                  <span className="text-xs font-semibold text-white">{alert.type}</span>
                </div>
                <p className="mt-1 max-w-md text-xs leading-relaxed text-slate-400">
                  {alert.description}
                </p>
                {!compact && alert.evidence && (
                  <p className="mt-1 max-w-md font-mono text-[11px] text-slate-500">
                    Evidence: {alert.evidence}
                  </p>
                )}
              </td>
              <td className="px-4 py-3">
                <Link
                  to={`/drones/${alert.droneId}`}
                  className="font-mono text-xs font-semibold text-slate-200 underline-offset-2 transition-colors hover:text-cyan-300 hover:underline"
                >
                  {alert.droneId}
                </Link>
              </td>
              <td className="px-4 py-3">
                <SeverityBadge severity={alert.severity} />
              </td>
              <td className="px-4 py-3">
                <StatusBadge status={alert.status} />
              </td>
              <td className="px-4 py-3 whitespace-nowrap">
                <p className="font-mono text-xs text-slate-200">{formatTime(alert.timestamp)}</p>
                <p className="text-[11px] text-slate-500">{formatRelativeTime(alert.timestamp)}</p>
              </td>
              {!compact && (
                <td className="px-4 py-3 text-right whitespace-nowrap">
                  <div className="inline-flex items-center gap-2">
                    <button
                      type="button"
                      disabled={alert.status !== 'New'}
                      onClick={() => onAcknowledge?.(alert.id)}
                      aria-label={`Acknowledge alert ${alert.id}`}
                      className="inline-flex items-center gap-1 rounded-lg border border-blue-500/35 bg-blue-500/10 px-2.5 py-1 text-xs font-medium text-blue-200 transition-colors hover:bg-blue-500/20 disabled:cursor-not-allowed disabled:opacity-35"
                    >
                      <Check className="h-3.5 w-3.5" aria-hidden="true" />
                      Acknowledge
                    </button>
                    <button
                      type="button"
                      disabled={alert.status === 'Resolved'}
                      onClick={() => onResolve?.(alert.id)}
                      aria-label={`Resolve alert ${alert.id}`}
                      className="inline-flex items-center gap-1 rounded-lg border border-green-500/35 bg-green-500/10 px-2.5 py-1 text-xs font-medium text-green-200 transition-colors hover:bg-green-500/20 disabled:cursor-not-allowed disabled:opacity-35"
                    >
                      <CheckCheck className="h-3.5 w-3.5" aria-hidden="true" />
                      Resolve
                    </button>
                  </div>
                </td>
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
