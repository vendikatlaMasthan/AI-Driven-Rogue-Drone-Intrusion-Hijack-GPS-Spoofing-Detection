import { useMemo, useState } from 'react';
import { Filter, X, Search, ShieldAlert, CheckCircle2, Clock } from 'lucide-react';
import { useDroneSOC } from '../context/DroneSOCContext';
import { SEVERITIES, ALERT_STATUSES } from '../data/sampleData';
import { AlertsTable } from '../components/tables/AlertsTable';

export function AlertsIncidents() {
  const { alerts, updateAlertStatus } = useDroneSOC();
  const [severityFilter, setSeverityFilter] = useState('All');
  const [statusFilter, setStatusFilter] = useState('All');
  const [query, setQuery] = useState('');

  const filteredAlerts = useMemo(() => {
    const q = query.trim().toLowerCase();
    return alerts.filter((alert) => {
      const matchesSeverity = severityFilter === 'All' || alert.severity === severityFilter;
      const matchesStatus = statusFilter === 'All' || alert.status === statusFilter;
      const matchesQuery =
        !q ||
        alert.id.toLowerCase().includes(q) ||
        alert.droneId.toLowerCase().includes(q) ||
        alert.type.toLowerCase().includes(q) ||
        alert.description.toLowerCase().includes(q);
      return matchesSeverity && matchesStatus && matchesQuery;
    });
  }, [alerts, severityFilter, statusFilter, query]);

  const hasFilters = severityFilter !== 'All' || statusFilter !== 'All' || query.trim() !== '';

  const counts = useMemo(
    () => ({
      newCount: alerts.filter((a) => a.status === 'New').length,
      ackCount: alerts.filter((a) => a.status === 'Acknowledged').length,
      resolvedCount: alerts.filter((a) => a.status === 'Resolved').length,
      criticalCount: alerts.filter((a) => a.severity === 'Critical').length,
    }),
    [alerts]
  );

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Triage KPI Strip */}
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <div className="soc-card overflow-hidden p-4">
          <div className="absolute inset-x-0 top-0 h-[2px] bg-red-500/80" aria-hidden="true" />
          <div className="flex items-center justify-between">
            <span className="font-mono text-[10px] uppercase tracking-wider text-slate-400">New Unread</span>
            <ShieldAlert className="h-4 w-4 text-red-400" aria-hidden="true" />
          </div>
          <p className="mt-2 font-mono text-2xl font-bold text-red-300">{counts.newCount}</p>
        </div>
        <div className="soc-card overflow-hidden p-4">
          <div className="absolute inset-x-0 top-0 h-[2px] bg-blue-400/80" aria-hidden="true" />
          <div className="flex items-center justify-between">
            <span className="font-mono text-[10px] uppercase tracking-wider text-slate-400">Acknowledged</span>
            <Clock className="h-4 w-4 text-blue-400" aria-hidden="true" />
          </div>
          <p className="mt-2 font-mono text-2xl font-bold text-blue-300">{counts.ackCount}</p>
        </div>
        <div className="soc-card overflow-hidden p-4">
          <div className="absolute inset-x-0 top-0 h-[2px] bg-green-400/80" aria-hidden="true" />
          <div className="flex items-center justify-between">
            <span className="font-mono text-[10px] uppercase tracking-wider text-slate-400">Resolved</span>
            <CheckCircle2 className="h-4 w-4 text-green-400" aria-hidden="true" />
          </div>
          <p className="mt-2 font-mono text-2xl font-bold text-green-300">{counts.resolvedCount}</p>
        </div>
        <div className="soc-card overflow-hidden p-4">
          <div className="absolute inset-x-0 top-0 h-[2px] bg-orange-400/80" aria-hidden="true" />
          <div className="flex items-center justify-between">
            <span className="font-mono text-[10px] uppercase tracking-wider text-slate-400">Critical Total</span>
            <ShieldAlert className="h-4 w-4 text-orange-400" aria-hidden="true" />
          </div>
          <p className="mt-2 font-mono text-2xl font-bold text-orange-300">{counts.criticalCount}</p>
        </div>
      </div>

      {/* Filters & Incident Table */}
      <section className="soc-card hud-corners overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-4 border-b border-soc-border px-5 py-4">
          <div className="flex flex-wrap items-center gap-3">
            <span className="inline-flex items-center gap-1.5 font-mono text-[10.5px] font-semibold uppercase tracking-wider text-cyan-300">
              <Filter className="h-3.5 w-3.5" aria-hidden="true" />
              Triage Filters
            </span>

            <div className="relative">
              <Search
                className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-500"
                aria-hidden="true"
              />
              <input
                type="search"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Search ID, drone, type..."
                aria-label="Search alerts"
                className="w-48 rounded-lg border border-soc-border-bright bg-soc-void py-1.5 pl-8 pr-2.5 text-xs text-slate-100 placeholder:text-slate-500 focus:border-cyan-400 focus:outline-none sm:w-56"
              />
            </div>

            <label className="flex items-center gap-2 text-xs text-slate-400">
              <span>Severity</span>
              <select
                value={severityFilter}
                onChange={(e) => setSeverityFilter(e.target.value)}
                aria-label="Filter alerts by severity"
                className="rounded-lg border border-soc-border-bright bg-soc-void px-2.5 py-1.5 text-xs text-slate-100 focus:border-cyan-400 focus:outline-none"
              >
                <option value="All">All Severities</option>
                {SEVERITIES.map((sev) => (
                  <option key={sev} value={sev}>
                    {sev}
                  </option>
                ))}
              </select>
            </label>

            <label className="flex items-center gap-2 text-xs text-slate-400">
              <span>Status</span>
              <select
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
                aria-label="Filter alerts by status"
                className="rounded-lg border border-soc-border-bright bg-soc-void px-2.5 py-1.5 text-xs text-slate-100 focus:border-cyan-400 focus:outline-none"
              >
                <option value="All">All Statuses</option>
                {ALERT_STATUSES.map((st) => (
                  <option key={st} value={st}>
                    {st}
                  </option>
                ))}
              </select>
            </label>

            {hasFilters && (
              <button
                type="button"
                onClick={() => {
                  setSeverityFilter('All');
                  setStatusFilter('All');
                  setQuery('');
                }}
                className="inline-flex items-center gap-1 rounded-lg border border-soc-border-bright px-2.5 py-1.5 text-xs text-slate-300 transition-colors hover:border-cyan-500/40 hover:text-cyan-200"
              >
                <X className="h-3.5 w-3.5" aria-hidden="true" />
                Clear
              </button>
            )}
          </div>

          <span className="font-mono text-xs text-slate-400">
            Showing <span className="font-semibold text-white">{filteredAlerts.length}</span> / {alerts.length}
          </span>
        </div>

        {/* Quick Severity Filter Pills */}
        <div className="flex flex-wrap items-center gap-2 border-b border-soc-border/70 bg-soc-panel/60 px-5 py-2.5">
          {['All', ...SEVERITIES].map((sev) => {
            const active = severityFilter === sev;
            return (
              <button
                key={sev}
                type="button"
                onClick={() => setSeverityFilter(sev)}
                className={`rounded-full border px-2.5 py-0.5 font-mono text-[10.5px] font-medium transition-colors ${
                  active
                    ? 'border-cyan-400/60 bg-cyan-500/15 text-cyan-200'
                    : 'border-soc-border bg-soc-void/60 text-slate-400 hover:border-soc-border-bright hover:text-slate-200'
                }`}
              >
                {sev}
              </button>
            );
          })}
        </div>

        <AlertsTable
          alerts={filteredAlerts}
          onAcknowledge={(id) => updateAlertStatus(id, 'Acknowledged')}
          onResolve={(id) => updateAlertStatus(id, 'Resolved')}
        />
      </section>
    </div>
  );
}
