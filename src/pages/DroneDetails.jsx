import { GPSIntegrity } from '../components/charts/GPSIntegrity';
import { useEffect } from 'react';
import { Link, useParams } from 'react-router-dom';
import {
  ArrowLeft,
  BatteryCharging,
  Compass,
  Gauge,
  MapPin,
  Radio,
  ShieldAlert,
  ShieldCheck,
  Clock,
  AlertOctagon,
  Activity,
} from 'lucide-react';
import { useDroneSOC } from '../context/DroneSOCContext';
import { SecurityBadge } from '../components/badges/SecurityBadge';
import { ConnectionBadge } from '../components/badges/ConnectionBadge';
import { LiveDroneMap } from '../components/map/LiveDroneMap';
import { DroneTelemetryHistoryChart } from '../components/charts/DroneTelemetryHistoryChart';
import { ActivityTimeline } from '../components/widgets/ActivityTimeline';
import { AlertsTable } from '../components/tables/AlertsTable';
import { formatCoord, formatRelativeTime, formatTime } from '../utils/formatters';
import { formatEvidenceSummary } from '../services/adapters';

export function DroneDetails() {
  const { id } = useParams();
  const {
    drones,
    flightPaths,
    telemetryHistory,
    alerts,
    updateAlertStatus,
    fetchDroneDetail,
    gpsPoints, isLiveBackend,
  } = useDroneSOC();

  useEffect(() => {
    if (isLiveBackend && id) {
      fetchDroneDetail(id);
    }
  }, [isLiveBackend, id, fetchDroneDetail]);

  const drone = drones.find((d) => d.id.toLowerCase() === String(id).toLowerCase());

  if (!drone) {
    return (
      <div className="soc-card hud-corners hud-corners-red animate-fade-in flex flex-col items-center justify-center px-6 py-16 text-center">
        <div className="flex h-14 w-14 items-center justify-center rounded-full border border-red-500/40 bg-red-500/15 text-red-300">
          <AlertOctagon className="h-7 w-7" aria-hidden="true" />
        </div>
        <h2 className="mt-4 text-xl font-semibold text-white">Drone not found</h2>
        <p className="mt-2 max-w-md text-sm text-slate-400">
          No tracked aircraft matches identifier{' '}
          <span className="rounded bg-soc-void px-1.5 py-0.5 font-mono text-red-300">{id}</span>.
          Verify the callsign or return to Live Monitoring.
        </p>
        <div className="mt-6 flex flex-wrap justify-center gap-3">
          <Link
            to="/monitoring"
            className="soc-btn border-cyan-500/40 bg-cyan-500/15 text-cyan-200 hover:bg-cyan-500/25"
          >
            <ArrowLeft className="h-4 w-4" aria-hidden="true" />
            Back to Live Monitoring
          </Link>
          <Link
            to="/"
            className="soc-btn border-soc-border-bright bg-soc-elevated/60 text-slate-200 hover:text-white"
          >
            Command Home
          </Link>
        </div>
      </div>
    );
  }

  const relatedAlerts = alerts.filter((a) => a.droneId === drone.id);
  const histData = telemetryHistory[drone.id] || [];
  const batteryPct = Math.round(drone.battery_pct);
  const batteryColor =
    batteryPct <= 25 ? 'bg-red-500' : batteryPct <= 50 ? 'bg-orange-400' : 'bg-green-400';

  const isUnauthorizedCtrl =
    drone.controller.includes('UNK') ||
    drone.controller.includes('UNVERIFIED') ||
    drone.controller.includes('SIM');

  const isSuspicious = drone.security === 'suspicious';

  const securityTimeline = relatedAlerts.map((a) => ({
    id: `sec-${a.id}`,
    title: `${a.id} · ${a.type} (${a.status})`,
    detail: formatEvidenceSummary(a.evidence) || a.description,
    tone: a.severity,
    timestamp: a.timestamp,
  }));

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Tactical Dossier Header Banner */}
      <section
        className={`soc-card hud-corners p-5 ${
          isSuspicious ? 'hud-corners-red border-red-500/40' : 'border-cyan-500/25'
        }`}
      >
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3.5">
            <Link
              to="/monitoring"
              className="inline-flex h-10 w-10 items-center justify-center rounded-lg border border-soc-border-bright bg-soc-panel text-slate-300 transition-colors hover:border-cyan-400/50 hover:text-cyan-200"
              aria-label="Back to Live Monitoring"
            >
              <ArrowLeft className="h-4 w-4" />
            </Link>
            <div>
              <p className="soc-eyebrow">// Aircraft Security Dossier</p>
              <div className="mt-1 flex flex-wrap items-center gap-2.5">
                <h2 className="font-mono text-2xl font-bold tracking-tight text-white">
                  {drone.id}
                </h2>
                <span className="text-sm font-medium text-slate-400">{drone.name}</span>
                <span
                  className={`rounded-full border px-2.5 py-0.5 font-mono text-[10px] font-semibold uppercase tracking-wider ${
                    drone.registered
                      ? 'border-green-500/35 bg-green-500/10 text-green-300'
                      : 'border-red-500/45 bg-red-500/15 text-red-200'
                  }`}
                >
                  {drone.registered ? 'Registered ID' : 'Unregistered Rogue'}
                </span>
              </div>
              <p className="mt-1 font-mono text-[11px] text-slate-400">
                ZONE: {drone.zone || 'Bengaluru Sector'} · STATUS:{' '}
                <span className="uppercase text-slate-200">{drone.status}</span> · ALERTS:{' '}
                <span className={relatedAlerts.length > 0 ? 'text-red-300' : 'text-green-300'}>
                  {relatedAlerts.length}
                </span>
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <ConnectionBadge connection={drone.connection} />
            <SecurityBadge security={drone.security} />
          </div>
        </div>

        {/* Authorization Banner Strip */}
        <div
          className={`mt-4 flex flex-wrap items-center justify-between gap-3 rounded-lg border px-4 py-2.5 text-xs ${
            isUnauthorizedCtrl || !drone.registered
              ? 'border-red-500/35 bg-red-500/10 text-red-200'
              : 'border-green-500/30 bg-green-500/10 text-green-200'
          }`}
        >
          <span className="inline-flex items-center gap-2 font-medium">
            {isUnauthorizedCtrl || !drone.registered ? (
              <ShieldAlert className="h-4 w-4 text-red-400" aria-hidden="true" />
            ) : (
              <ShieldCheck className="h-4 w-4 text-green-400" aria-hidden="true" />
            )}
            {isUnauthorizedCtrl || !drone.registered
              ? 'AUTHORIZATION ALERT: Unverified identity or unauthorized control link signature detected.'
              : 'AUTHORIZATION VERIFIED: Valid registry ID and authenticated ground station command uplink.'}
          </span>
          <span className="font-mono text-[11px]">CTRL: {drone.controller}</span>
        </div>
      </section>

      {/* Telemetry Cards + Position Lock Mini Map */}
      <div className="grid grid-cols-1 gap-4 xl:grid-cols-12">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:col-span-7">
          <div className="soc-card p-4">
            <div className="flex items-center justify-between font-mono text-[10px] uppercase tracking-wider text-slate-400">
              <span>Coordinates</span>
              <MapPin className="h-4 w-4 text-cyan-300" aria-hidden="true" />
            </div>
            <p className="mt-2 font-mono text-base font-semibold text-white">
              {formatCoord(drone.lat)}, {formatCoord(drone.lon)}
            </p>
            <p className="mt-1 text-xs text-slate-400">{drone.zone || 'Bengaluru Airspace'}</p>
          </div>

          <div className="soc-card p-4">
            <div className="flex items-center justify-between font-mono text-[10px] uppercase tracking-wider text-slate-400">
              <span>Battery Reserve</span>
              <BatteryCharging className="h-4 w-4 text-green-300" aria-hidden="true" />
            </div>
            <div className="mt-2 flex items-baseline justify-between">
              <span className="font-mono text-2xl font-bold text-white">{batteryPct}%</span>
              <span className="font-mono text-[10px] uppercase text-slate-400">
                {batteryPct <= 25 ? 'Critical' : batteryPct <= 50 ? 'Moderate' : 'Nominal'}
              </span>
            </div>
            <div className="mt-2.5 h-2 w-full overflow-hidden rounded-full bg-soc-void">
              <div
                className={`h-full rounded-full transition-all duration-500 ${batteryColor}`}
                style={{ width: `${batteryPct}%` }}
              />
            </div>
          </div>

          <div className="soc-card p-4">
            <div className="flex items-center justify-between font-mono text-[10px] uppercase tracking-wider text-slate-400">
              <span>Altitude (AGL)</span>
              <Compass className="h-4 w-4 text-blue-300" aria-hidden="true" />
            </div>
            <p className="mt-2 font-mono text-2xl font-bold text-white">
              {drone.altitude_m.toFixed(1)} <span className="text-xs font-normal text-slate-400">m</span>
            </p>
            <p className="mt-1 text-xs text-slate-400">Barometric / GNSS (Sim)</p>
          </div>

          <div className="soc-card p-4">
            <div className="flex items-center justify-between font-mono text-[10px] uppercase tracking-wider text-slate-400">
              <span>Ground Speed</span>
              <Gauge className="h-4 w-4 text-orange-300" aria-hidden="true" />
            </div>
            <p className="mt-2 font-mono text-2xl font-bold text-white">
              {drone.speed_mps.toFixed(1)} <span className="text-xs font-normal text-slate-400">m/s</span>
            </p>
            <p className="mt-1 text-xs text-slate-400">
              {drone.speed_mps > 20 ? 'Exceeds 20 m/s limit' : 'Nominal corridor speed'}
            </p>
          </div>

          <div className="soc-card p-4">
            <div className="flex items-center justify-between font-mono text-[10px] uppercase tracking-wider text-slate-400">
              <span>Controller Auth</span>
              <Radio className="h-4 w-4 text-cyan-300" aria-hidden="true" />
            </div>
            <p className="mt-2 font-mono text-base font-semibold text-white">{drone.controller}</p>
            <p className={`mt-1 text-xs ${isUnauthorizedCtrl ? 'text-red-300' : 'text-green-300'}`}>
              {isUnauthorizedCtrl ? 'Unverified RF signature' : 'Authenticated ground station'}
            </p>
          </div>

          <div className="soc-card p-4">
            <div className="flex items-center justify-between font-mono text-[10px] uppercase tracking-wider text-slate-400">
              <span>Last Heartbeat</span>
              <Clock className="h-4 w-4 text-slate-300" aria-hidden="true" />
            </div>
            <p className="mt-2 font-mono text-base font-semibold text-white">
              {formatTime(drone.lastSeen)}
            </p>
            <p className="mt-1 text-xs text-slate-400">{formatRelativeTime(drone.lastSeen)}</p>
          </div>
        </div>

        <div className="soc-card hud-corners flex flex-col p-3 xl:col-span-5">
          <div className="mb-2 flex items-center justify-between px-1">
            <span className="font-mono text-[10px] font-semibold uppercase tracking-wider text-cyan-300">
              Position Lock &amp; Trail
            </span>
            <span className="font-mono text-[10px] text-slate-500">
              {(flightPaths[drone.id] || []).length} pts
            </span>
          </div>
          <LiveDroneMap
            drones={[drone]}
            flightPaths={flightPaths}
            showPaths={true}
            showGeofences={true}
            height={285}
            zoom={13}
            selectedDroneId={drone.id}
            interactiveNavigation={false}
          />
        </div>
      </div>

      {(isLiveBackend || (gpsPoints && drone.registered)) && <GPSIntegrity replay={gpsPoints} key={drone.id} id={drone.id} />}

      {/* Flight History Chart + Security Events Timeline */}
      <section className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        <div className="soc-card p-5 lg:col-span-7">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <div>
              <p className="soc-eyebrow">Flight History</p>
              <h3 className="mt-0.5 flex items-center gap-2 text-sm font-semibold text-white">
                <Activity className="h-4 w-4 text-cyan-400" aria-hidden="true" />
                Altitude &amp; Velocity Profile (Simulated)
              </h3>
            </div>
            <div className="flex items-center gap-3 font-mono text-[10px] text-slate-400">
              <span className="inline-flex items-center gap-1.5">
                <span className="h-2 w-2 rounded-full bg-soc-blue" />
                Altitude (m)
              </span>
              <span className="inline-flex items-center gap-1.5">
                <span className="h-2 w-2 rounded-full bg-soc-cyan" />
                Speed (m/s)
              </span>
            </div>
          </div>
          <DroneTelemetryHistoryChart data={histData} height={240} />
        </div>

        <div className="soc-card p-5 lg:col-span-5">
          <p className="soc-eyebrow">Audit Trail</p>
          <h3 className="mb-4 mt-0.5 text-sm font-semibold text-white">
            Security Event Timeline
          </h3>
          <div className="max-h-[240px] overflow-y-auto pr-1">
            <ActivityTimeline items={securityTimeline} maxItems={6} />
          </div>
        </div>
      </section>

      {/* Related Alerts Table */}
      <section className="soc-card overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-soc-border px-5 py-4">
          <div className="flex items-center gap-2">
            <ShieldAlert className="h-4 w-4 text-red-400" aria-hidden="true" />
            <h3 className="text-sm font-semibold text-white">
              Alerts Linked to {drone.id} ({relatedAlerts.length})
            </h3>
          </div>
        </div>
        <AlertsTable
          alerts={relatedAlerts}
          onAcknowledge={(alertId) => updateAlertStatus(alertId, 'Acknowledged')}
          onResolve={(alertId) => updateAlertStatus(alertId, 'Resolved')}
          emptyTitle={`No security alerts recorded for ${drone.id}`}
          emptyDescription="This drone has no simulated intrusion or anomaly alerts in the current session."
        />
      </section>
    </div>
  );
}
