import { useEffect, useMemo, useState } from 'react';
import { Download, FileText, ShieldAlert, CheckCircle2, Radar } from 'lucide-react';
import { useDroneSOC } from '../context/DroneSOCContext';
import { ALERT_TYPES, SEVERITIES, THREAT_TYPE_META } from '../data/sampleData';
import { api } from '../services/api';
import { adaptTrendSeries } from '../services/adapters';
import { AlertsByTypeChart } from '../components/charts/AlertsByTypeChart';
import { SecurityDistributionChart } from '../components/charts/SecurityDistributionChart';
import { ThreatTrendChart } from '../components/charts/ThreatTrendChart';
import { SeverityBreakdownChart } from '../components/charts/SeverityBreakdownChart';
import { DroneSummaryTable } from '../components/tables/DroneSummaryTable';
import { StatCard } from '../components/cards/StatCard';
import { downloadSampleReport } from '../utils/reportExport';

export function Reports() {
  const { drones, alerts, trendSeries, metrics, isLiveBackend, pushToast } = useDroneSOC();
  const [summary, setSummary] = useState(null);

  useEffect(() => {
    if (!isLiveBackend) {
      setSummary(null);
      return;
    }
    let cancelled = false;
    api
      .get('/api/reports/summary')
      .then((res) => {
        if (!cancelled) setSummary(res);
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [isLiveBackend, alerts.length, drones.length]);

  const alertsByTypeData = useMemo(() => {
    return ALERT_TYPES.map((type) => ({
      name: THREAT_TYPE_META[type]?.shortLabel || type,
      fullName: type,
      count:
        summary?.alerts_by_type?.[type] ??
        alerts.filter((a) => a.type === type).length,
    }));
  }, [alerts, summary]);

  const severityData = useMemo(() => {
    return SEVERITIES.map((sev) => ({
      name: sev,
      count:
        summary?.alerts_by_severity?.[sev] ??
        alerts.filter((a) => a.severity === sev).length,
    }));
  }, [alerts, summary]);

  const activeTrendSeries = useMemo(() => {
    const adapted = adaptTrendSeries(summary);
    return adapted.length > 0 ? adapted : trendSeries;
  }, [summary, trendSeries]);

  const resolvedCount =
    summary?.totals?.resolved_alerts ??
    alerts.filter((a) => a.status === 'Resolved').length;
  const totalAlertsCount = summary?.totals?.alerts ?? alerts.length;
  const resolvedRate =
    summary?.totals?.resolution_rate_pct !== undefined
      ? Math.round(summary.totals.resolution_rate_pct)
      : totalAlertsCount > 0
        ? Math.round((resolvedCount / totalAlertsCount) * 100)
        : 0;

  const handleDownload = () => {
    downloadSampleReport({ drones, alerts });
    pushToast(
      'Downloaded dronesoc-sample-report.csv (marked SAMPLE REPORT).',
      'green',
      'Sample Report Exported'
    );
  };

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header + Export CTA */}
      <section className="soc-card hud-corners flex flex-wrap items-center justify-between gap-4 p-5">
        <div>
          <p className="soc-eyebrow">// Executive Security Analytics</p>
          <h2 className="mt-1 text-base font-semibold text-white">
            Airspace Incident Summary &amp; CSV Export
          </h2>
          <p className="mt-1 text-xs text-slate-400">
            Generated purely client-side from simulated fleet telemetry and sample incident records.
          </p>
        </div>

        <button
          type="button"
          onClick={handleDownload}
          className="soc-btn border-cyan-500/45 bg-cyan-500/15 text-xs text-cyan-200 hover:bg-cyan-500/25"
        >
          <Download className="h-4 w-4" aria-hidden="true" />
          Download sample report
        </button>
      </section>

      {/* Summary KPIs */}
      <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          title="Total Threats Logged"
          value={metrics.totalAlerts}
          subtitle={`${metrics.openAlerts} unresolved`}
          icon={ShieldAlert}
          accent="red"
        />
        <StatCard
          title="Resolution Rate"
          value={`${resolvedRate}%`}
          subtitle={`${resolvedCount} of ${alerts.length} alerts resolved`}
          icon={CheckCircle2}
          accent="green"
        />
        <StatCard
          title="Fleet Monitored"
          value={metrics.totalTracked}
          subtitle={`${metrics.totalRegistered} registered · ${metrics.unregistered} rogue`}
          icon={Radar}
          accent="cyan"
        />
        <StatCard
          title="Export Status"
          value="SAMPLE"
          subtitle="Marked Demo / Simulated CSV"
          icon={FileText}
          accent="orange"
        />
      </section>

      {/* Analytics Grid Row 1 */}
      <section className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        <div className="soc-card p-5 lg:col-span-7">
          <p className="soc-eyebrow">Threat Distribution</p>
          <h3 className="mt-0.5 text-sm font-semibold text-white">Alerts by Threat Type</h3>
          <p className="mb-3 text-xs text-slate-400">Counts across all six detection categories</p>
          <AlertsByTypeChart data={alertsByTypeData} height={270} />
        </div>

        <div className="soc-card p-5 lg:col-span-5">
          <p className="soc-eyebrow">Fleet Posture</p>
          <h3 className="mt-0.5 text-sm font-semibold text-white">Normal vs Suspicious</h3>
          <p className="mb-2 text-xs text-slate-400">Real-time simulated aircraft classification</p>
          <SecurityDistributionChart
            normalCount={metrics.normal}
            suspiciousCount={metrics.suspicious}
            height={270}
          />
        </div>
      </section>

      {/* Analytics Grid Row 2 */}
      <section className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        <div className="soc-card p-5 lg:col-span-8">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <div>
              <p className="soc-eyebrow">Activity Trend</p>
              <h3 className="mt-0.5 text-sm font-semibold text-white">Threats Over Time</h3>
            </div>
            <div className="flex items-center gap-4 font-mono text-[10px] text-slate-400">
              <span className="inline-flex items-center gap-1.5">
                <span className="h-2 w-2 rounded-full bg-soc-red" />
                Detected Threats
              </span>
              <span className="inline-flex items-center gap-1.5">
                <span className="h-2 w-2 rounded-full bg-soc-orange" />
                Suspicious Drones
              </span>
            </div>
          </div>
          <ThreatTrendChart data={activeTrendSeries} height={240} variant="line" />
        </div>

        <div className="soc-card p-5 lg:col-span-4">
          <p className="soc-eyebrow">Severity Mix</p>
          <h3 className="mt-0.5 text-sm font-semibold text-white">Incidents by Severity</h3>
          <p className="mb-2 text-xs text-slate-400">Critical, High, Medium &amp; Low split</p>
          <SeverityBreakdownChart data={severityData} height={230} />
        </div>
      </section>

      {/* Per-Drone Activity Summary Table */}
      <section className="soc-card overflow-hidden">
        <div className="border-b border-soc-border px-5 py-4">
          <p className="soc-eyebrow">Fleet Audit</p>
          <h3 className="mt-0.5 text-sm font-semibold text-white">Per-Drone Activity Summary</h3>
        </div>
        <DroneSummaryTable drones={drones} alerts={alerts} />
      </section>
    </div>
  );
}
