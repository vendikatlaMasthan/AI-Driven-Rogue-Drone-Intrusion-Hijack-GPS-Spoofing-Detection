import { Link } from 'react-router-dom';
import { ShieldAlert, Sliders, Cpu, AlertTriangle } from 'lucide-react';
import { useDroneSOC } from '../context/DroneSOCContext';
import { ALERT_TYPES, THREAT_TYPE_META } from '../data/sampleData';
import { ThreatTypeCard } from '../components/cards/ThreatTypeCard';
import { severityRank } from '../utils/formatters';

export function ThreatDetection() {
  const { alerts } = useDroneSOC();

  const cards = ALERT_TYPES.map((type) => {
    const matching = alerts.filter((a) => a.type === type);
    const openCount = matching.filter((a) => a.status !== 'Resolved').length;
    const latestAlert = matching[0] || null;
    const highestSeverity = matching.reduce((best, curr) => {
      if (!best) return curr.severity;
      return severityRank(curr.severity) > severityRank(best) ? curr.severity : best;
    }, THREAT_TYPE_META[type]?.defaultSeverity);

    return {
      type,
      meta: {
        ...THREAT_TYPE_META[type],
        defaultSeverity: highestSeverity,
      },
      count: matching.length,
      openCount,
      latestAlert,
    };
  });

  const activeThreatTypes = cards.filter((c) => c.openCount > 0).length;
  const criticalCount = alerts.filter((a) => a.severity === 'Critical' && a.status !== 'Resolved').length;

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Command Header */}
      <section className="soc-card hud-corners flex flex-wrap items-center justify-between gap-4 p-5">
        <div className="flex items-start gap-3.5">
          <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-lg border border-red-500/40 bg-red-500/15 text-red-300 shadow-glow-red">
            <ShieldAlert className="h-5 w-5" aria-hidden="true" />
          </div>
          <div>
            <p className="soc-eyebrow">// Simulated Threat Intelligence</p>
            <h2 className="mt-1 text-base font-semibold text-white">
              Six-Vector Anomaly &amp; Intrusion Detection Matrix
            </h2>
            <p className="mt-1 text-xs text-slate-400">
              {activeThreatTypes} of 6 vectors currently have active alerts ({criticalCount} unresolved critical).
              All detection indicators and confidence figures are pre-written simulated evidence for demo display.
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <span className="inline-flex items-center gap-1.5 rounded-lg border border-cyan-500/30 bg-cyan-500/10 px-3 py-1.5 font-mono text-[11px] text-cyan-200">
            <Cpu className="h-3.5 w-3.5" aria-hidden="true" />
            RULE ENGINE: DEMO
          </span>
          <Link
            to="/simulation"
            className="soc-btn border-cyan-500/40 bg-cyan-500/15 text-xs text-cyan-200 hover:bg-cyan-500/25"
          >
            <Sliders className="h-3.5 w-3.5" aria-hidden="true" />
            Inject Test Attack
          </Link>
        </div>
      </section>

      {/* Active Vector Strip */}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
        {cards.map((c) => (
          <div key={`mini-${c.type}`} className="soc-card px-3 py-2.5 text-center">
            <p className="truncate font-mono text-[9.5px] uppercase tracking-wider text-slate-400">
              {THREAT_TYPE_META[c.type]?.shortLabel}
            </p>
            <div className="mt-1 flex items-center justify-center gap-1.5 font-mono text-lg font-bold">
              <span className={c.openCount > 0 ? 'text-red-300' : 'text-green-300'}>
                {c.openCount}
              </span>
              {c.openCount > 0 && <AlertTriangle className="h-3.5 w-3.5 text-orange-400" aria-hidden="true" />}
            </div>
          </div>
        ))}
      </div>

      {/* Six Threat Vector Cards with Evidence */}
      <section className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
        {cards.map((item) => (
          <ThreatTypeCard key={item.type} {...item} />
        ))}
      </section>
    </div>
  );
}
