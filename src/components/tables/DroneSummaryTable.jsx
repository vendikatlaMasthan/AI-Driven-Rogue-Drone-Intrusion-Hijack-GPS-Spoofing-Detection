import { Link } from 'react-router-dom';
import { SecurityBadge } from '../badges/SecurityBadge';
import { ConnectionBadge } from '../badges/ConnectionBadge';

export function DroneSummaryTable({ drones, alerts }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[700px] border-collapse text-left text-sm">
        <thead>
          <tr className="border-b border-soc-border text-[11px] font-semibold uppercase tracking-wider text-slate-400">
            <th className="px-4 py-3">Drone</th>
            <th className="px-4 py-3">Registration</th>
            <th className="px-4 py-3">Connection</th>
            <th className="px-4 py-3">Security</th>
            <th className="px-4 py-3 text-right">Battery</th>
            <th className="px-4 py-3 text-right">Total Alerts</th>
            <th className="px-4 py-3 text-right">Open</th>
            <th className="px-4 py-3 text-right">Resolved</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-soc-border/60">
          {drones.map((drone) => {
            const related = alerts.filter((a) => a.droneId === drone.id);
            const openCount = related.filter((a) => a.status !== 'Resolved').length;
            const resolvedCount = related.filter((a) => a.status === 'Resolved').length;

            return (
              <tr key={drone.id} className="transition-colors hover:bg-soc-elevated/55">
                <td className="px-4 py-3">
                  <Link
                    to={`/drones/${drone.id}`}
                    className="font-mono font-semibold text-cyan-300 hover:text-cyan-200 hover:underline"
                  >
                    {drone.id}
                  </Link>
                  <p className="text-xs text-slate-400">{drone.name}</p>
                </td>
                <td className="px-4 py-3 text-xs">
                  {drone.registered ? (
                    <span className="text-slate-300">Registered</span>
                  ) : (
                    <span className="font-semibold text-red-300">Unregistered</span>
                  )}
                </td>
                <td className="px-4 py-3">
                  <ConnectionBadge connection={drone.connection} />
                </td>
                <td className="px-4 py-3">
                  <SecurityBadge security={drone.security} />
                </td>
                <td className="px-4 py-3 text-right font-mono text-xs text-slate-200">
                  {Math.round(drone.battery_pct)}%
                </td>
                <td className="px-4 py-3 text-right font-mono text-xs font-semibold text-white">
                  {related.length}
                </td>
                <td className="px-4 py-3 text-right font-mono text-xs text-orange-300">
                  {openCount}
                </td>
                <td className="px-4 py-3 text-right font-mono text-xs text-green-300">
                  {resolvedCount}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
