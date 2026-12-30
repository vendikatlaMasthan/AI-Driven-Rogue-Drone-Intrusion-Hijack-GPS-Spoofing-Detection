import { useEffect } from 'react';
import { useDroneSOC } from '../context/DroneSOCContext';

export function useSimulation() {
  const { simulation, connectionMode, tickSimulation, toggleSimulation } = useDroneSOC();

  useEffect(() => {
    // Only run local random drift ticks when disconnected from backend (Demo mode)
    if (connectionMode === 'live' || !simulation.isRunning) return undefined;

    const timerId = window.setInterval(() => {
      tickSimulation();
    }, simulation.tickIntervalMs);

    return () => {
      window.clearInterval(timerId);
    };
  }, [connectionMode, simulation.isRunning, simulation.tickIntervalMs, tickSimulation]);

  return {
    isRunning: simulation.isRunning,
    tickCount: simulation.tickCount,
    lastUpdated: simulation.lastUpdated,
    tickIntervalMs: simulation.tickIntervalMs,
    toggleSimulation,
  };
}
