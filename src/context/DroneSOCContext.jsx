import { createContext, useContext, useReducer, useCallback, useMemo } from 'react';
import {
  INITIAL_DRONES,
  INITIAL_ALERTS,
  INITIAL_TREND_SERIES,
  SIMULATION_SCENARIOS,
  buildInitialFlightPaths,
  buildInitialTelemetryHistory,
} from '../data/sampleData';
import { clamp, formatShortTime, formatTime } from '../utils/formatters';

const DroneSOCContext = createContext(null);

function cloneInitialState() {
  const drones = INITIAL_DRONES.map((d) => ({ ...d }));
  return {
    drones,
    flightPaths: buildInitialFlightPaths(drones),
    telemetryHistory: buildInitialTelemetryHistory(drones),
    alerts: INITIAL_ALERTS.map((a) => ({ ...a })),
    trendSeries: INITIAL_TREND_SERIES.map((t) => ({ ...t })),
    simulation: {
      isRunning: true,
      tickIntervalMs: 2000,
      tickCount: 0,
      lastUpdated: new Date().toISOString(),
    },
    lastSimulationResult: null,
    eventLog: [
      {
        id: 'LOG-INIT',
        timestamp: new Date().toISOString(),
        label: 'Command Centre Online',
        detail: 'Loaded 8 registered drones, 1 unregistered drone (DRN-666), 3 geofences, and 12 sample alerts.',
        tone: 'info',
      },
    ],
    toasts: [],
    nextAlertSeq: 1013,
  };
}

function reducer(state, action) {
  switch (action.type) {
    case 'SIMULATION_TICK': {
      const nowIso = new Date().toISOString();
      const shortTickLabel = formatTime(nowIso).slice(3); // MM:SS
      const nextPaths = { ...state.flightPaths };
      const nextHistory = { ...state.telemetryHistory };

      const updatedDrones = state.drones.map((drone) => {
        if (drone.status === 'inactive' || drone.connection === 'lost') {
          return drone;
        }

        const latJitter = (Math.random() - 0.5) * 0.0014;
        const lonJitter = (Math.random() - 0.5) * 0.0014;
        const nextLat = Number(clamp(drone.lat + latJitter, 12.905, 13.045).toFixed(5));
        const nextLon = Number(clamp(drone.lon + lonJitter, 77.52, 77.685).toFixed(5));

        const altDelta = (Math.random() - 0.48) * 6;
        const nextAlt = Number(clamp(drone.altitude_m + altDelta, 35, 195).toFixed(1));

        const speedMin = drone.security === 'suspicious' ? 18 : 5;
        const speedMax = drone.security === 'suspicious' ? 35 : 19;
        const speedDelta = (Math.random() - 0.5) * 2.2;
        const nextSpeed = Number(clamp(drone.speed_mps + speedDelta, speedMin, speedMax).toFixed(1));

        const batteryDrain = 0.12 + Math.random() * 0.25;
        const nextBattery = Number((drone.battery_pct <= 12 ? 95 : drone.battery_pct - batteryDrain).toFixed(1));

        const existingPath = nextPaths[drone.id] || [];
        nextPaths[drone.id] = [...existingPath.slice(-15), [nextLat, nextLon]];

        const existingHist = nextHistory[drone.id] || [];
        nextHistory[drone.id] = [
          ...existingHist.slice(-11),
          {
            time: shortTickLabel,
            altitude: Math.round(nextAlt),
            speed: nextSpeed,
            battery: Math.round(nextBattery),
          },
        ];

        return {
          ...drone,
          lat: nextLat,
          lon: nextLon,
          altitude_m: nextAlt,
          speed_mps: nextSpeed,
          battery_pct: nextBattery,
          lastSeen: nowIso,
        };
      });

      return {
        ...state,
        drones: updatedDrones,
        flightPaths: nextPaths,
        telemetryHistory: nextHistory,
        simulation: {
          ...state.simulation,
          tickCount: state.simulation.tickCount + 1,
          lastUpdated: nowIso,
        },
      };
    }

    case 'TOGGLE_SIMULATION': {
      return {
        ...state,
        simulation: {
          ...state.simulation,
          isRunning: !state.simulation.isRunning,
        },
      };
    }

    case 'UPDATE_ALERT_STATUS': {
      const { alertId, status } = action.payload;
      const target = state.alerts.find((a) => a.id === alertId);
      const updatedAlerts = state.alerts.map((alert) =>
        alert.id === alertId ? { ...alert, status } : alert
      );
      const logEntry = target
        ? {
            id: `LOG-ACT-${Date.now().toString(36).slice(-4)}`,
            timestamp: new Date().toISOString(),
            label: `Alert ${status}`,
            detail: `${alertId} (${target.type}) on ${target.droneId} marked as ${status}.`,
            tone: status === 'Resolved' ? 'green' : 'info',
          }
        : null;

      return {
        ...state,
        alerts: updatedAlerts,
        eventLog: logEntry ? [logEntry, ...state.eventLog].slice(0, 14) : state.eventLog,
      };
    }

    case 'TRIGGER_SCENARIO': {
      const scenario = SIMULATION_SCENARIOS.find((s) => s.id === action.payload);
      if (!scenario) return state;

      const nowIso = new Date().toISOString();
      const newAlertId = `ALT-${state.nextAlertSeq}`;

      const newAlert = {
        id: newAlertId,
        type: scenario.alertType,
        droneId: scenario.targetDroneId,
        severity: scenario.severity,
        status: 'New',
        timestamp: nowIso,
        description: scenario.alertDescription,
        evidence: scenario.evidence,
      };

      const nextPaths = { ...state.flightPaths };
      const updatedDrones = state.drones.map((drone) => {
        if (drone.id !== scenario.targetDroneId) return drone;
        const patched = { ...drone, ...scenario.dronePatch, lastSeen: nowIso };
        const existingPath = nextPaths[drone.id] || [];
        nextPaths[drone.id] = [...existingPath.slice(-15), [patched.lat, patched.lon]];
        return patched;
      });

      const normalCount = updatedDrones.filter((d) => d.security === 'normal').length;
      const suspiciousCount = updatedDrones.filter((d) => d.security === 'suspicious').length;
      const timeLabel = formatShortTime(nowIso);
      const lastPoint = state.trendSeries[state.trendSeries.length - 1];
      const nextThreatCount = Math.max(1, (lastPoint?.threats ?? 4) + (scenario.id === 'normal' ? -1 : 1));
      const updatedTrend = [
        ...state.trendSeries.slice(-9),
        {
          time: timeLabel,
          threats: nextThreatCount,
          normal: normalCount,
          suspicious: suspiciousCount,
        },
      ];

      const logEntry = {
        id: `LOG-${state.nextAlertSeq}`,
        timestamp: nowIso,
        label: scenario.label,
        detail: `${newAlertId} created for ${scenario.targetDroneId} (${scenario.severity}).`,
        tone: scenario.accent,
      };

      return {
        ...state,
        drones: updatedDrones,
        flightPaths: nextPaths,
        alerts: [newAlert, ...state.alerts],
        trendSeries: updatedTrend,
        lastSimulationResult: {
          scenarioId: scenario.id,
          label: scenario.label,
          accent: scenario.accent,
          alertId: newAlertId,
          alertType: scenario.alertType,
          severity: scenario.severity,
          droneId: scenario.targetDroneId,
          timestamp: nowIso,
          summary: scenario.alertDescription,
        },
        eventLog: [logEntry, ...state.eventLog].slice(0, 14),
        nextAlertSeq: state.nextAlertSeq + 1,
        simulation: {
          ...state.simulation,
          lastUpdated: nowIso,
        },
      };
    }

    case 'RESET_DEMO': {
      return cloneInitialState();
    }

    case 'ADD_TOAST': {
      return {
        ...state,
        toasts: [...state.toasts, action.payload].slice(-4),
      };
    }

    case 'REMOVE_TOAST': {
      return {
        ...state,
        toasts: state.toasts.filter((t) => t.id !== action.payload),
      };
    }

    default:
      return state;
  }
}

export function DroneSOCProvider({ children }) {
  const [state, dispatch] = useReducer(reducer, undefined, cloneInitialState);

  const pushToast = useCallback((message, tone = 'info', title = '') => {
    const id = `toast-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
    dispatch({
      type: 'ADD_TOAST',
      payload: { id, message, tone, title },
    });
    window.setTimeout(() => {
      dispatch({ type: 'REMOVE_TOAST', payload: id });
    }, 3600);
  }, []);

  const dismissToast = useCallback((id) => {
    dispatch({ type: 'REMOVE_TOAST', payload: id });
  }, []);

  const toggleSimulation = useCallback(() => {
    const nextState = !state.simulation.isRunning;
    dispatch({ type: 'TOGGLE_SIMULATION' });
    pushToast(
      nextState ? 'Live telemetry drift resumed (2 s interval).' : 'Live telemetry simulation paused.',
      nextState ? 'green' : 'orange',
      nextState ? 'Simulation Resumed' : 'Simulation Paused'
    );
  }, [state.simulation.isRunning, pushToast]);

  const updateAlertStatus = useCallback(
    (alertId, status) => {
      dispatch({ type: 'UPDATE_ALERT_STATUS', payload: { alertId, status } });
      pushToast(
        `${alertId} marked as ${status}.`,
        status === 'Resolved' ? 'green' : 'cyan',
        'Incident Updated'
      );
    },
    [pushToast]
  );

  const triggerScenario = useCallback(
    (scenarioId) => {
      const scenario = SIMULATION_SCENARIOS.find((s) => s.id === scenarioId);
      if (!scenario) return;
      dispatch({ type: 'TRIGGER_SCENARIO', payload: scenarioId });
      pushToast(
        `${scenario.alertType} injected on ${scenario.targetDroneId}.`,
        scenario.accent === 'red' ? 'red' : scenario.accent === 'green' ? 'green' : 'orange',
        `Simulated: ${scenario.label}`
      );
    },
    [pushToast]
  );

  const resetDemo = useCallback(() => {
    dispatch({ type: 'RESET_DEMO' });
    pushToast('All drones, flight paths, alerts, and trend charts restored to baseline.', 'cyan', 'Demo Reset');
  }, [pushToast]);

  const tickSimulation = useCallback(() => {
    dispatch({ type: 'SIMULATION_TICK' });
  }, []);

  const metrics = useMemo(() => {
    const totalTracked = state.drones.length;
    const totalRegistered = state.drones.filter((d) => d.registered).length;
    const unregistered = totalTracked - totalRegistered;
    const active = state.drones.filter((d) => d.status === 'active').length;
    const inactive = state.drones.filter((d) => d.status === 'inactive').length;
    const normal = state.drones.filter((d) => d.security === 'normal').length;
    const suspicious = state.drones.filter((d) => d.security === 'suspicious').length;
    const weak = state.drones.filter((d) => d.connection === 'weak').length;
    const lost = state.drones.filter((d) => d.connection === 'lost').length;
    const totalAlerts = state.alerts.length;
    const openAlerts = state.alerts.filter((a) => a.status !== 'Resolved').length;
    const newAlerts = state.alerts.filter((a) => a.status === 'New').length;
    const criticalAlerts = state.alerts.filter(
      (a) => a.severity === 'Critical' && a.status !== 'Resolved'
    ).length;

    // Airspace Security Health Score (0-100) derived strictly from simulated state
    const penalty = suspicious * 14 + criticalAlerts * 9 + unregistered * 10 + weak * 4 + lost * 5;
    const healthScore = clamp(100 - penalty, 12, 100);
    const threatLevel =
      criticalAlerts >= 2 || healthScore < 45
        ? { label: 'CRITICAL', code: 'LVL-4', tone: 'red' }
        : suspicious > 0 || criticalAlerts === 1 || healthScore < 70
          ? { label: 'ELEVATED', code: 'LVL-3', tone: 'orange' }
          : weak > 0 || openAlerts > 2
            ? { label: 'GUARDED', code: 'LVL-2', tone: 'cyan' }
            : { label: 'NOMINAL', code: 'LVL-1', tone: 'green' };

    return {
      totalTracked,
      totalRegistered,
      unregistered,
      active,
      inactive,
      normal,
      suspicious,
      weak,
      lost,
      totalAlerts,
      openAlerts,
      newAlerts,
      criticalAlerts,
      healthScore,
      threatLevel,
    };
  }, [state.drones, state.alerts]);

  const value = useMemo(
    () => ({
      ...state,
      metrics,
      tickSimulation,
      toggleSimulation,
      updateAlertStatus,
      triggerScenario,
      resetDemo,
      pushToast,
      dismissToast,
    }),
    [
      state,
      metrics,
      tickSimulation,
      toggleSimulation,
      updateAlertStatus,
      triggerScenario,
      resetDemo,
      pushToast,
      dismissToast,
    ]
  );

  return <DroneSOCContext.Provider value={value}>{children}</DroneSOCContext.Provider>;
}

export function useDroneSOC() {
  const ctx = useContext(DroneSOCContext);
  if (!ctx) {
    throw new Error('useDroneSOC must be used inside DroneSOCProvider');
  }
  return ctx;
}
