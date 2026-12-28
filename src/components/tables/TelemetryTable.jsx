import { useNavigate } from 'react-router-dom';
import { ChevronRight } from 'lucide-react';
import { SecurityBadge } from '../badges/SecurityBadge';
import { ConnectionBadge } from '../badges/ConnectionBadge';
import { formatCoord } from '../../utils/formatters';

export function TelemetryTable({ drones }) {
  const navigate = useNavigate();

  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[680px] border-collapse text-left text-sm">
        <thead>
          <tr className="border-b border-soc-border text-[11px] font-semibold uppercase tracking-wider text-slate-400">
            <th className="px-4 py-3">Drone ID</th>
            <th className="px-4 py-3">Latitude</th>
            <th className="px-4 py-3">Longitude</th>
            <th className="px-4 py-3 text-right">Altitude</th>
            <th className="px-4 py-3 text-right">Speed</th>
            <th className="px-4 py-3">Connection</th>
            <th className="px-4 py-3">Security</th>
            <th className="px-4 py-3 text-right">Action</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-soc-border/60">
          {drones.map((drone) => {
            const isSuspicious = drone.security === 'suspicious';
            return (
              <tr
                key={drone.id}
                onClick={() => navigate(`/drones/${drone.id}`)}
                className={`cursor-pointer transition-colors ${
                  isSuspicious
                    ? 'bg-red-500/[0.04] hover:bg-red-500/[0.09]'
                    : 'hover:bg-soc-elevated/70'
                }`}
                tabIndex={0}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' || e.key === ' ') {
                    e.preventDefault();
                    navigate(`/drones/${drone.id}`);
                  }
                }}
              >
                <td className="px-4 py-3">
                  <div className="flex items-center gap-2">
                    <span className="font-mono font-semibold text-white">{drone.id}</span>
                    {!drone.registered && (
                      <span className="rounded border border-red-500/40 bg-red-500/15 px-1.5 py-0.5 text-[10px] font-semibold uppercase text-red-300">
                        Rogue
                      </span>
                    )}
                  </div>
                  <p className="text-xs text-slate-400">{drone.name}</p>
                </td>
                <td className="px-4 py-3 font-mono text-xs text-slate-200">{formatCoord(drone.lat)}</td>
                <td className="px-4 py-3 font-mono text-xs text-slate-200">{formatCoord(drone.lon)}</td>
                <td className="px-4 py-3 text-right font-mono text-xs text-slate-200">
                  {drone.altitude_m.toFixed(1)} m
                </td>
                <td className="px-4 py-3 text-right font-mono text-xs text-slate-200">
                  {drone.speed_mps.toFixed(1)} m/s
                </td>
                <td className="px-4 py-3">
                  <ConnectionBadge connection={drone.connection} />
                </td>
                <td className="px-4 py-3">
                  <SecurityBadge security={drone.security} />
                </td>
                <td className="px-4 py-3 text-right">
                  <span className="inline-flex items-center gap-0.5 text-xs font-medium text-cyan-300">
                    Details
                    <ChevronRight className="h-3.5 w-3.5" aria-hidden="true" />
                  </span>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
