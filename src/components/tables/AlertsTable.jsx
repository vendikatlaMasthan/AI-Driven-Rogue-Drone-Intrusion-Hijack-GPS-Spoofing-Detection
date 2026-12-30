import { Fragment, useState } from 'react';
import { Link } from 'react-router-dom';
import { Check, CheckCheck, ChevronDown, ChevronRight, ShieldCheck } from 'lucide-react';
import { SeverityBadge } from '../badges/SeverityBadge';
import { StatusBadge } from '../badges/StatusBadge';
import { formatRelativeTime, formatTime } from '../../utils/formatters';
import { formatEvidenceSummary } from '../../services/adapters';

function renderEvidenceValue(val) {
  if (val === null || val === undefined) return '—';
  if (typeof val === 'object') return JSON.stringify(val);
  return String(val);
}

export function AlertsTable({
  alerts,
  onAcknowledge,
  onResolve,
  compact = false,
  emptyTitle = 'No alerts match the selected filters',
  emptyDescription = 'Try clearing your severity or status filters, or trigger a simulated incident from the Simulation Control Panel.',
}) {
  const [expandedIds, setExpandedIds] = useState({});

  const toggleExpand = (id) => {
    setExpandedIds((prev) => ({ ...prev, [id]: !prev[id] }));
  };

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
          {alerts.map((alert) => {
            const isExpanded = Boolean(expandedIds[alert.id]);
            const hasEvidence =
              alert.evidence &&
              (typeof alert.evidence === 'string'
                ? alert.evidence.trim().length > 0
                : Object.keys(alert.evidence).length > 0);
            const evidenceSummary = formatEvidenceSummary(alert.evidence);

            return (
              <Fragment key={alert.id}>
                <tr className="align-top transition-colors hover:bg-soc-elevated/55">
                  <td className="px-4 py-3">
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-xs font-semibold text-cyan-300">{alert.id}</span>
                      <span className="text-xs font-semibold text-white">{alert.type}</span>
                    </div>
                    <p className="mt-1 max-w-md text-xs leading-relaxed text-slate-400">
                      {alert.description}
                    </p>
                    {!compact && hasEvidence && (
                      <div className="mt-1.5 flex flex-wrap items-center gap-2">
                        <button
                          type="button"
                          onClick={() => toggleExpand(alert.id)}
                          aria-expanded={isExpanded}
                          className="inline-flex items-center gap-1 rounded border border-soc-border-bright bg-soc-void/70 px-2 py-0.5 font-mono text-[10.5px] text-cyan-300 transition-colors hover:border-cyan-400/50 hover:text-cyan-200"
                        >
                          {isExpanded ? (
                            <ChevronDown className="h-3 w-3" aria-hidden="true" />
                          ) : (
                            <ChevronRight className="h-3 w-3" aria-hidden="true" />
                          )}
                          Evidence
                        </button>
                        {!isExpanded && evidenceSummary && (
                          <span className="max-w-md truncate font-mono text-[10.5px] text-slate-500">
                            {evidenceSummary}
                          </span>
                        )}
                      </div>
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

                {!compact && isExpanded && hasEvidence && (
                  <tr className="bg-soc-void/65">
                    <td colSpan={6} className="px-4 py-3">
                      <div className="rounded-lg border border-soc-border-bright bg-soc-panel/80 p-3">
                        <p className="mb-2 font-mono text-[10px] font-semibold uppercase tracking-wider text-cyan-300">
                          Forensic Evidence ({alert.id})
                        </p>
                        {typeof alert.evidence === 'string' ? (
                          <p className="font-mono text-xs text-slate-300">{alert.evidence}</p>
                        ) : (
                          <dl className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-4">
                            {Object.entries(alert.evidence).map(([key, value]) => (
                              <div
                                key={key}
                                className="rounded border border-soc-border bg-soc-void/75 px-2.5 py-1.5"
                              >
                                <dt className="font-mono text-[10px] uppercase tracking-wider text-slate-500">
                                  {key}
                                </dt>
                                <dd className="mt-0.5 break-all font-mono text-xs font-semibold text-slate-200">
                                  {renderEvidenceValue(value)}
                                </dd>
                              </div>
                            ))}
                          </dl>
                        )}
                      </div>
                    </td>
                  </tr>
                )}
              </Fragment>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
