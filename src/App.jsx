import { HashRouter, Routes, Route, Navigate } from 'react-router-dom';
import { DroneSOCProvider } from './context/DroneSOCContext';
import { AppShell } from './components/layout/AppShell';
import { DashboardHome } from './pages/DashboardHome';
import { LiveMonitoring } from './pages/LiveMonitoring';
import { ThreatDetection } from './pages/ThreatDetection';
import { DroneDetails } from './pages/DroneDetails';
import { AlertsIncidents } from './pages/AlertsIncidents';
import { SimulationControl } from './pages/SimulationControl';
import { Reports } from './pages/Reports';

export default function App() {
  return (
    <DroneSOCProvider>
      <HashRouter>
        <AppShell>
          <Routes>
            <Route path="/" element={<DashboardHome />} />
            <Route path="/monitoring" element={<LiveMonitoring />} />
            <Route path="/threats" element={<ThreatDetection />} />
            <Route path="/drones/:id" element={<DroneDetails />} />
            <Route path="/alerts" element={<AlertsIncidents />} />
            <Route path="/simulation" element={<SimulationControl />} />
            <Route path="/reports" element={<Reports />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </AppShell>
      </HashRouter>
    </DroneSOCProvider>
  );
}
