import { useEffect } from 'react';
import { useDroneSOC } from '../context/DroneSOCContext';

export function useSimulation() {
  const { simulation, tickSimulation, toggleSimulation } = useDroneSOC();

  useEffect(() => {
    if (!simulation.isRunning) return undefined;

    const timerId = window.setInterval(() => {
      tickSimulation();
    }, simulation.tickIntervalMs);

    return () => {
      window.clearInterval(timerId);
    };
  }, [simulation.isRunning, simulation.tickIntervalMs, tickSimulation]);

  return {
    isRunning: simulation.isRunning,
    tickCount: simulation.tickCount,
    lastUpdated: simulation.lastUpdated,
    tickIntervalMs: simulation.tickIntervalMs,
    toggleSimulation,
  };
}
