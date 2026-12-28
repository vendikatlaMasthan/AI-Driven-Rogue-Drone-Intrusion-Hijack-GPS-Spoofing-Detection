import { useState } from 'react';
import { useLocation } from 'react-router-dom';
import { Sidebar } from './Sidebar';
import { Topbar } from './Topbar';
import { ToastContainer } from './ToastContainer';
import { useSimulation } from '../../hooks/useSimulation';

const ROUTE_META = [
  { match: (p) => p === '/', code: 'CMD-01', title: 'Airspace Command Home', subtitle: 'Threat posture, fleet telemetry & live security activity' },
  { match: (p) => p.startsWith('/monitoring'), code: 'TAC-02', title: 'Live Drone Monitoring', subtitle: 'Interactive geofence map, flight trails & radar sweep' },
  { match: (p) => p.startsWith('/threats'), code: 'INT-03', title: 'Threat Detection Matrix', subtitle: 'Six simulated attack vectors & forensic indicator profiles' },
  { match: (p) => p.startsWith('/drones/'), code: 'UAV-ID', title: 'Aircraft Security Dossier', subtitle: 'Detailed telemetry, flight history & incident log' },
  { match: (p) => p.startsWith('/alerts'), code: 'INC-04', title: 'Alerts & Incident Triage', subtitle: 'Filter, inspect evidence, acknowledge & resolve events' },
  { match: (p) => p.startsWith('/simulation'), code: 'SIM-05', title: 'Attack Simulation Deck', subtitle: 'Controlled synthetic intrusion & spoofing event injection' },
  { match: (p) => p.startsWith('/reports'), code: 'ANL-06', title: 'Analytics & Sample Reports', subtitle: 'Threat distribution, activity trends & CSV export' },
];

export function AppShell({ children }) {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const { pathname } = useLocation();

  // Drives the global 2-second telemetry drift simulation with automatic unmount cleanup
  useSimulation();

  const meta = ROUTE_META.find((r) => r.match(pathname)) || {
    code: 'SOC',
    title: 'DroneSOC Command Centre',
    subtitle: 'Airspace security operations dashboard',
  };

  return (
    <div className="flex min-h-screen bg-soc-void text-slate-100">
      <Sidebar isOpen={sidebarOpen} onClose={() => setSidebarOpen(false)} />

      <div className="flex min-w-0 flex-1 flex-col">
        <Topbar
          onOpenMenu={() => setSidebarOpen(true)}
          sectorCode={meta.code}
          pageTitle={meta.title}
          pageSubtitle={meta.subtitle}
        />

        <main className="command-canvas flex-1 p-4 lg:p-6">
          <div className="mx-auto max-w-[1480px]">{children}</div>
        </main>
      </div>

      <ToastContainer />
    </div>
  );
}
