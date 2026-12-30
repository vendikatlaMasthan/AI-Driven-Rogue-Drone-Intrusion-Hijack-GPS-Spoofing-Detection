import { useMemo } from 'react';
import { Link } from 'react-router-dom';
import {
  ShieldCheck,
  Activity,
  PowerOff,
  ShieldAlert,
  Radar,
  ArrowRight,
  Sliders,
  Crosshair,
  AlertTriangle,
} from 'lucide-react';
import { useDroneSOC } from '../context/DroneSOCContext';
import { StatCard } from '../components/cards/StatCard';
import { ThreatTrendChart } from '../components/charts/ThreatTrendChart';
import { SecurityDistributionChart } from '../components/charts/SecurityDistributionChart';
import { AlertsTable } from '../components/tables/AlertsTable';
import { SecurityHealthGauge } from '../components/widgets/SecurityHealthGauge';
import { ActivityTimeline } from '../components/widgets/ActivityTimeline';

export function DashboardHome() {
  const { alerts, trendSeries, metrics, eventLog, simulation, updateAlertStatus } = useDroneSOC();
  const latestFiveAlerts = alerts.slice(0, 5);

  const timelineItems = useMemo(() => {
    const alertEntries = alerts.slice(0, 5).map((a) => ({
      id: `al-${a.id}`,
      title: `${a.id} · ${a.type}`,
      detail: a.description,
      droneId: a.droneId,
      tone: a.severity,
      timestamp: a.timestamp,
    }));
    const logEntries = eventLog.slice(0, 3).map((l) => ({
      id: `ev-${l.id}`,
      title: l.label,
      detail: l.detail,
      droneId: null,
      tone: l.tone,
      timestamp: l.timestamp,
    }));
    return [...alertEntries, ...logEntries]
      .sort((a, b) => new Date(b.timestamp) - new Date(a.timestamp))
      .slice(0, 6);
  }, [alerts, eventLog]);

  const isCriticalPosture = metrics.threatLevel.tone === 'red';

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Large Security Overview Command Banner */}
      <section
        aria-label="Airspace security overview"
        className={`soc-card hud-corners overflow-hidden p-5 lg:p-6 ${
          isCriticalPosture ? 'hud-corners-red border-red-500/35' : 'border-cyan-500/25'
        }`}
      >
        <div
          className={`pointer-events-none absolute -right-20 -top-24 h-64 w-64 rounded-full blur-3xl ${
            isCriticalPosture ? 'bg-red-500/12' : 'bg-cyan-500/10'
          }`}
          aria-hidden="true"
        />

        <div className="relative grid grid-cols-1 items-center gap-6 lg:grid-cols-12">
          {/* Left Security Briefing */}
          <div className="lg:col-span-5">
            <p className="soc-eyebrow">{simulation.source ? 'PX4 · ' + simulation.source : '// Sector 04 · Bengaluru Airspace Command'}</p>
            <h2 className="mt-2 text-2xl font-bold tracking-tight text-white">
              Airspace Defense Overview
            </h2>
            <p className="mt-2 text-sm leading-relaxed text-slate-400">
              Monitoring{' '}
              <span className="font-mono font-semibold text-white">{metrics.totalTracked}</span>{' '}
              tracks across 3 simulated geofence zones. Detection engine status:{' '}
              <span className="font-medium text-cyan-300">
                {simulation.isRunning ? 'Active Sweep (2s)' : 'Telemetry Hold'}
              </span>
              .
            </p>

            <div className="mt-5 flex flex-wrap gap-2.5">
              <Link
                to="/monitoring"
                className="soc-btn border-cyan-500/45 bg-cyan-500/15 text-xs text-cyan-200 hover:bg-cyan-500/25"
              >
                <Crosshair className="h-3.5 w-3.5" aria-hidden="true" />
                Open Tactical Map
              </Link>
              <Link
                to="/simulation"
                className="soc-btn border-soc-border-bright bg-soc-panel text-xs text-slate-200 hover:border-orange-500/45 hover:text-orange-200"
              >
                <Sliders className="h-3.5 w-3.5" aria-hidden="true" />
                Simulation Deck
              </Link>
            </div>
          </div>

          {/* Center Health Gauge */}
          <div className="flex justify-center border-y border-soc-border py-4 lg:col-span-3 lg:border-x lg:border-y-0 lg:py-0">
            <SecurityHealthGauge score={metrics.healthScore} threatLevel={metrics.threatLevel} />
          </div>

          {/* Right Tactical Threat Readout */}
          <div className="grid grid-cols-2 gap-3 lg:col-span-4">
            <div className="rounded-lg border border-red-500/30 bg-red-500/10 p-3">
              <p className="font-mono text-[10px] uppercase tracking-wider text-red-200/80">
                Critical Open
              </p>
              <p className="mt-1 font-mono text-2xl font-bold text-red-300">
                {metrics.criticalAlerts}
              </p>
              <p className="text-[10.5px] text-red-200/70">Requires triage</p>
            </div>
            <div className="rounded-lg border border-orange-500/30 bg-orange-500/10 p-3">
              <p className="font-mono text-[10px] uppercase tracking-wider text-orange-200/80">
                Unregistered
              </p>
              <p className="mt-1 font-mono text-2xl font-bold text-orange-300">
                {metrics.unregistered}
              </p>
              <p className="text-[10.5px] text-orange-200/70">Rogue ID active</p>
            </div>
            <div className="rounded-lg border border-soc-border-bright bg-soc-void/60 p-3">
              <p className="font-mono text-[10px] uppercase tracking-wider text-slate-400">
                Weak / Lost RF
              </p>
              <p className="mt-1 font-mono text-xl font-bold text-white">
                {metrics.weak} <span className="text-slate-500">/</span> {metrics.lost}
              </p>
              <p className="text-[10.5px] text-slate-400">Signal quality</p>
            </div>
            <div className="rounded-lg border border-soc-border-bright bg-soc-void/60 p-3">
              <p className="font-mono text-[10px] uppercase tracking-wider text-slate-400">
                Sim Ticks
              </p>
              <p className="mt-1 font-mono text-xl font-bold text-cyan-300">
                {simulation.tickCount}
              </p>
              <p className="text-[10.5px] text-slate-400">Telemetry cycles</p>
            </div>
          </div>
        </div>
      </section>

      {/* Fleet Statistics KPI Grid */}
      <section aria-label="Drone fleet statistics" className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-5">
        <StatCard
          title="Total Registered"
          value={metrics.totalRegistered}
          subtitle={`+${metrics.unregistered} unregistered (${metrics.totalTracked} total)`}
          icon={Radar}
          accent="cyan"
        />
        <StatCard
          title="Active Drones"
          value={metrics.active}
          subtitle="Broadcasting telemetry"
          icon={Activity}
          accent="green"
        />
        <StatCard
          title="Inactive Drones"
          value={metrics.inactive}
          subtitle={`${metrics.lost} with lost C2 link`}
          icon={PowerOff}
          accent="slate"
        />
        <StatCard
          title="Detected Threats"
          value={metrics.openAlerts}
          subtitle={`${metrics.totalAlerts} total · ${metrics.newAlerts} new`}
          icon={ShieldAlert}
          accent="red"
        />
        <StatCard
          title="Normal / Suspicious"
          value={`${metrics.normal} / ${metrics.suspicious}`}
          subtitle="Fleet security split"
          icon={ShieldCheck}
          accent={metrics.suspicious > 0 ? 'orange' : 'green'}
          extra={
            <div className="h-1.5 w-full overflow-hidden rounded-full bg-soc-void">
              <div className="flex h-full">
                <div
                  className="bg-soc-cyan transition-all duration-300"
                  style={{
                    width: `${(metrics.normal / Math.max(1, metrics.totalTracked)) * 100}%`,
                  }}
                />
                <div
                  className="bg-soc-red transition-all duration-300"
                  style={{
                    width: `${(metrics.suspicious / Math.max(1, metrics.totalTracked)) * 100}%`,
                  }}
                />
              </div>
            </div>
          }
        />
      </section>

      {/* Trend Chart + Status Distribution + Live Timeline */}
      <section className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        <div className="soc-card p-5 lg:col-span-5">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
            <div>
              <p className="soc-eyebrow">Telemetry Trend</p>
              <h3 className="mt-1 text-sm font-semibold text-white">Threat vs. Normal Fleet</h3>
            </div>
            <div className="flex items-center gap-3 font-mono text-[10px] text-slate-400">
              <span className="inline-flex items-center gap-1.5">
                <span className="h-2 w-2 rounded-full bg-soc-red" />
                Threats
              </span>
              <span className="inline-flex items-center gap-1.5">
                <span className="h-2 w-2 rounded-full bg-soc-cyan" />
                Normal
              </span>
            </div>
          </div>
          <ThreatTrendChart data={trendSeries} height={250} variant="area" />
        </div>

        <div className="soc-card p-5 lg:col-span-3">
          <p className="soc-eyebrow">Posture Split</p>
          <h3 className="mt-1 text-sm font-semibold text-white">Drone Status Distribution</h3>
          <div className="mt-2">
            <SecurityDistributionChart
              normalCount={metrics.normal}
              suspiciousCount={metrics.suspicious}
              height={240}
            />
          </div>
        </div>

        <div className="soc-card flex flex-col p-5 lg:col-span-4">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <p className="soc-eyebrow">Event Stream</p>
              <h3 className="mt-1 text-sm font-semibold text-white">Live Activity Timeline</h3>
            </div>
            <span className="inline-flex items-center gap-1.5 font-mono text-[10px] text-green-400">
              <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-green-400" />
              SYNC
            </span>
          </div>
          <div className="flex-1 overflow-y-auto pr-1">
            <ActivityTimeline items={timelineItems} maxItems={5} />
          </div>
        </div>
      </section>

      {/* Latest 5 Security Alerts */}
      <section className="soc-card overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-soc-border px-5 py-4">
          <div className="flex items-center gap-2.5">
            <AlertTriangle className="h-4 w-4 text-red-400" aria-hidden="true" />
            <div>
              <h3 className="text-sm font-semibold text-white">Priority Alerts (Latest 5)</h3>
              <p className="text-xs text-slate-400">
                Most recent simulated intrusions, spoofing anomalies, and link warnings
              </p>
            </div>
          </div>
          <Link
            to="/alerts"
            className="inline-flex items-center gap-1 font-mono text-xs font-medium text-cyan-300 transition-colors hover:text-cyan-200"
          >
            View all {metrics.totalAlerts} alerts
            <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
          </Link>
        </div>
        <AlertsTable
          alerts={latestFiveAlerts}
          compact
          onAcknowledge={(id) => updateAlertStatus(id, 'Acknowledged')}
          onResolve={(id) => updateAlertStatus(id, 'Resolved')}
        />
      </section>
    </div>
  );
}
