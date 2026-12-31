import {
  createContext,
  useContext,
  useReducer,
  useCallback,
  useMemo,
  useRef,
  useEffect,
} from 'react';
import {
  INITIAL_DRONES,
  INITIAL_ALERTS,
  INITIAL_TREND_SERIES,
  SIMULATION_SCENARIOS,
  buildInitialFlightPaths,
  buildInitialTelemetryHistory,
} from '../data/sampleData';
import { clamp, formatShortTime, formatTime } from '../utils/formatters';
import { api } from '../services/api';
import {
  SCENARIO_TO_BACKEND,
  adaptAlert,
  adaptDrone,
  adaptSimStatus,
  adaptTrendSeries,
} from '../services/adapters';
import { recorded, replayFrame, eventIndex, lastFrame } from '../services/replay';
import { useBackendStream } from '../hooks/useBackendStream';

const DroneSOCContext = createContext(null);

function cloneInitialState() {
  const drones = INITIAL_DRONES.map((d) => ({ ...d }));
  return {
    connectionMode: 'demo', // 'live' | 'demo'
    drones,
    flightPaths: buildInitialFlightPaths(drones),
    telemetryHistory: buildInitialTelemetryHistory(drones),
    alerts: INITIAL_ALERTS.map((a) => ({ ...a })),
    trendSeries: INITIAL_TREND_SERIES.map((t) => ({ ...t })),
    backendStats: null,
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
        detail: 'Connecting to DroneSOC backend (falling back to Demo mode if unreachable).',
        tone: 'info',
      },
    ],
    toasts: [],
    nextAlertSeq: 1013,
  };
}

function appendLog(eventLog, entry) {
  return [entry, ...eventLog].slice(0, 18);
}

function reducer(state, action) {
  if (recorded) {
    switch (action.type) {
      case 'SIMULATION_TICK':
        return state.simulation.isRunning ? replayFrame(state, state.index+1, true, state.changes) : state;
      case 'TOGGLE_SIMULATION':
        return state.index === lastFrame ? replayFrame(state, 0, true)
          : replayFrame(state, state.index, !state.simulation.isRunning, state.changes);
      case 'TRIGGER_SCENARIO':
        return replayFrame(state, eventIndex(action.payload.id), false);
      case 'RESET_DEMO':
        return replayFrame(state, 0, true);
      case 'UPDATE_ALERT_STATUS':
        return replayFrame(state, state.index, state.simulation.isRunning,
          { ...state.changes, [action.payload.id]: action.payload.status });
    }
  }
  switch (action.type) {
    case 'SET_CONNECTION_MODE': {
      const mode = action.payload;
      if (state.connectionMode === mode) return state;
      return {
        ...state,
        connectionMode: mode,
        eventLog: appendLog(state.eventLog, {
          id: `LOG-CONN-${Date.now().toString(36).slice(-4)}`,
          timestamp: new Date().toISOString(),
          label: mode === 'live' ? 'Backend Connected' : 'Demo Mode Active',
          detail:
            mode === 'live'
              ? 'WebSocket stream established with FastAPI backend.'
              : 'Backend unreachable; using local simulated sample data.',
          tone: mode === 'live' ? 'green' : 'orange',
        }),
      };
    }

    case 'WS_DRONES': {
      const incoming = (action.payload || []).map(adaptDrone).filter(Boolean);
      if (!incoming.length) return { ...state, drones: [], flightPaths: {}, telemetryHistory: {} };
      const nowIso = new Date().toISOString();
      const shortTickLabel = formatTime(nowIso).slice(3);
      const nextPaths = { ...state.flightPaths };
      const nextHistory = { ...state.telemetryHistory };

      incoming.forEach((d) => {
        const existingPath = nextPaths[d.id] || [];
        const lastPt = existingPath[existingPath.length - 1];
        if (!lastPt || lastPt[0] !== d.lat || lastPt[1] !== d.lon) {
          nextPaths[d.id] = [...existingPath.slice(-19), [d.lat, d.lon]];
        }

        const existingHist = nextHistory[d.id] || [];
        nextHistory[d.id] = [
          ...existingHist.slice(-15),
          {
            time: shortTickLabel,
            altitude: Math.round(d.altitude_m),
            speed: Number(d.speed_mps.toFixed(1)),
            battery: Math.round(d.battery_pct),
          },
        ];
      });

      return {
        ...state,
        connectionMode: 'live',
        drones: incoming,
        flightPaths: nextPaths,
        telemetryHistory: nextHistory,
      };
    }

    case 'WS_FLIGHT_PATHS': {
      const incoming = action.payload || {};
      return {
        ...state,
        flightPaths: { ...state.flightPaths, ...incoming },
      };
    }

    case 'WS_ALERTS_SNAPSHOT': {
      const list = (action.payload || []).map(adaptAlert).filter(Boolean);
      return {
        ...state,
        connectionMode: 'live',
        alerts: list,
      };
    }

    case 'WS_ALERT_NEW': {
      const alert = adaptAlert(action.payload);
      if (!alert) return state;
      const exists = state.alerts.some((a) => a.id === alert.id);
      const updated = exists
        ? state.alerts.map((a) => (a.id === alert.id ? alert : a))
        : [alert, ...state.alerts];
      return {
        ...state,
        alerts: updated,
        eventLog: appendLog(state.eventLog, {
          id: `LOG-${alert.id}`,
          timestamp: alert.timestamp,
          label: alert.type,
          detail: `${alert.id} (${alert.severity}) raised on ${alert.droneId}.`,
          tone: alert.severity === 'Critical' || alert.severity === 'High' ? 'red' : 'orange',
        }),
      };
    }

    case 'WS_ALERT_UPDATE': {
      const alert = adaptAlert(action.payload);
      if (!alert) return state;
      const exists = state.alerts.some((a) => a.id === alert.id);
      const updated = exists
        ? state.alerts.map((a) => (a.id === alert.id ? alert : a))
        : [alert, ...state.alerts];
      return {
        ...state,
        alerts: updated,
        eventLog: appendLog(state.eventLog, {
          id: `LOG-UPD-${alert.id}-${Date.now().toString(36).slice(-3)}`,
          timestamp: new Date().toISOString(),
          label: `Alert ${alert.status}`,
          detail: `${alert.id} (${alert.type}) on ${alert.droneId} is now ${alert.status}.`,
          tone: alert.status === 'Resolved' ? 'green' : 'info',
        }),
      };
    }

    case 'WS_STATS': {
      const stats = action.payload;
      if (!stats) return state;
      const trend = adaptTrendSeries(stats);
      return {
        ...state,
        backendStats: stats,
        trendSeries: trend.length > 0 ? trend : state.trendSeries,
      };
    }

    case 'WS_STATUS': {
      const sim = adaptSimStatus(action.payload);
      if (!sim) return state;
      return {
        ...state,
        simulation: {
          ...state.simulation,
          ...sim,
        },
      };
    }

    case 'SET_DRONE_DETAIL_CACHE': {
      const { droneId, flightPath, telemetryHistory } = action.payload;
      return {
        ...state,
        flightPaths:
          Array.isArray(flightPath) && flightPath.length > 0
            ? { ...state.flightPaths, [droneId]: flightPath }
            : state.flightPaths,
        telemetryHistory:
          Array.isArray(telemetryHistory) && telemetryHistory.length > 0
            ? { ...state.telemetryHistory, [droneId]: telemetryHistory }
            : state.telemetryHistory,
      };
    }

    case 'SET_LAST_SIM_RESULT': {
      return {
        ...state,
        lastSimulationResult: action.payload,
      };
    }

    case 'SIMULATION_TICK': {
      // Used ONLY in Demo mode when backend is unreachable
      const nowIso = new Date().toISOString();
      const shortTickLabel = formatTime(nowIso).slice(3);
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
        eventLog: logEntry ? appendLog(state.eventLog, logEntry) : state.eventLog,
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
        eventLog: appendLog(state.eventLog, logEntry),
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

    case 'RESET_LIVE_UI': {
      return {
        ...state,
        lastSimulationResult: null,
        flightPaths: {},
        telemetryHistory: {},
        eventLog: appendLog(state.eventLog, {
          id: `LOG-RST-${Date.now().toString(36).slice(-4)}`,
          timestamp: new Date().toISOString(),
          label: 'System Reset',
          detail: 'Backend alerts, telemetry history, and drone states reset to baseline.',
          tone: 'info',
        }),
      };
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
  const [state, dispatch] = useReducer(reducer, undefined, () => recorded ? replayFrame(cloneInitialState(), 0, true) : cloneInitialState());
  const modeRef = useRef(state.connectionMode);
  useEffect(() => {
    modeRef.current = state.connectionMode;
  }, [state.connectionMode]);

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

  const handleWsMessage = useCallback(
    (type, data) => {
      switch (type) {
        case 'drones':
          dispatch({ type: 'WS_DRONES', payload: data });
          break;
        case 'alerts_snapshot':
          dispatch({ type: 'WS_ALERTS_SNAPSHOT', payload: data });
          break;
        case 'flight_paths':
          dispatch({ type: 'WS_FLIGHT_PATHS', payload: data });
          break;
        case 'stats':
          dispatch({ type: 'WS_STATS', payload: data });
          break;
        case 'status':
          dispatch({ type: 'WS_STATUS', payload: data });
          break;
        case 'alert':
          dispatch({ type: 'WS_ALERT_NEW', payload: data });
          if (data?.id) {
            pushToast(
              `${data.type} on ${data.droneId} (${data.severity}).`,
              data.severity === 'Critical' || data.severity === 'High' ? 'red' : 'orange',
              `New Alert · ${data.id}`
            );
          }
          break;
        case 'alert_update':
          dispatch({ type: 'WS_ALERT_UPDATE', payload: data });
          break;
        default:
          break;
      }
    },
    [pushToast]
  );

  const handleWsStateChange = useCallback(async (wsState) => {
    if (wsState === 'connected') {
      dispatch({ type: 'SET_CONNECTION_MODE', payload: 'live' });
      try {
        // Ensure simulator is running automatically if backend started stopped
        const st = await api.get('/api/simulator/status');
        if (st && !st.source && !st.is_running) {
          const started = await api.post('/api/simulator/start');
          dispatch({ type: 'WS_STATUS', payload: started });
        }
      } catch {
        // Snapshot over WS will still arrive
      }
    } else {
      dispatch({ type: 'SET_CONNECTION_MODE', payload: 'demo' });
    }
  }, []);

  useBackendStream({
    onMessage: handleWsMessage,
    onStateChange: handleWsStateChange,
  });

  const toggleSimulation = useCallback(async () => {
    if (modeRef.current === 'live') {
      const targetRunning = !state.simulation.isRunning;
      try {
        const res = await api.post(
          targetRunning ? '/api/simulator/start' : '/api/simulator/stop'
        );
        dispatch({ type: 'WS_STATUS', payload: res });
        pushToast(
          targetRunning
            ? 'Backend telemetry simulator resumed.'
            : 'Backend telemetry simulator paused.',
          targetRunning ? 'green' : 'orange',
          targetRunning ? 'Simulator Started' : 'Simulator Paused'
        );
        return;
      } catch (err) {
        pushToast(err.message || 'Failed to toggle simulator.', 'red', 'Backend Error');
        return;
      }
    }

    if (recorded) return dispatch({type:'TOGGLE_SIMULATION'});
    const nextState = !state.simulation.isRunning;
    dispatch({ type: 'TOGGLE_SIMULATION' });
    pushToast(
      nextState ? 'Live telemetry drift resumed (2 s interval).' : 'Live telemetry simulation paused.',
      nextState ? 'green' : 'orange',
      nextState ? 'Simulation Resumed' : 'Simulation Paused'
    );
  }, [state.simulation.isRunning, pushToast]);

  const updateAlertStatus = useCallback(
    async (alertId, status) => {
      if (recorded) return dispatch({type:'UPDATE_ALERT_STATUS',payload:{id:alertId,status}});
      if (modeRef.current === 'live') {
        try {
          const updated = await api.patch(`/api/alerts/${encodeURIComponent(alertId)}`, {
            status,
          });
          dispatch({ type: 'WS_ALERT_UPDATE', payload: updated });
          pushToast(
            `${alertId} marked as ${status}.`,
            status === 'Resolved' ? 'green' : 'cyan',
            'Incident Updated'
          );
          return;
        } catch (err) {
          pushToast(err.message || 'Failed to update alert.', 'red', 'Update Failed');
          return;
        }
      }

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
    async (scenarioId) => {
      if (recorded) {
        if (eventIndex(scenarioId) < 0) return;
        dispatch({type:'TRIGGER_SCENARIO',payload:{id:scenarioId}});
        pushToast('Replay paused at the recorded event. Open Alerts for evidence.', 'cyan', 'X500 replay');
        return;
      }
      if (modeRef.current === 'live') {
        const backendName = SCENARIO_TO_BACKEND[scenarioId] || scenarioId;
        const meta = SIMULATION_SCENARIOS.find((s) => s.id === scenarioId);
        try {
          const res = await api.post(`/api/simulator/scenario/${backendName}`, {});
          const targetId = res?.target_drone_id || meta?.targetDroneId || 'DRN-001';
          const label = meta?.label || backendName.replace(/_/g, ' ');
          const accent =
            backendName === 'normal'
              ? 'green'
              : backendName === 'unknown_drone' || backendName.startsWith('gps_spoof')
                ? 'red'
                : 'orange';

          dispatch({
            type: 'SET_LAST_SIM_RESULT',
            payload: {
              scenarioId,
              label,
              accent,
              alertId: backendName.toUpperCase(),
              alertType: meta?.alertType || label,
              severity: meta?.severity || (accent === 'red' ? 'High' : 'Medium'),
              droneId: targetId,
              timestamp: new Date().toISOString(),
              summary: res.queued ? `Queued ${backendName} for next observation.` : `Injected '${backendName}' on ${targetId} (${res?.packets_processed ?? 0} packets processed).`,
            },
          });
          pushToast(
            res.queued ? `Queued ${backendName} for next observation.` : `Scenario '${backendName}' injected on ${targetId}.`,
            accent,
            `Simulated: ${label}`
          );
          return;
        } catch (err) {
          pushToast(err.message || 'Scenario injection failed.', 'red', 'Backend Error');
          return;
        }
      }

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

  const resetDemo = useCallback(async () => {
    if (recorded) return dispatch({type:'RESET_DEMO'});
    if (modeRef.current === 'live') {
      try {
        const reset = await api.post('/api/simulator/reset');
        if (reset.retained_history) {
          pushToast('PX4 detectors reset. Flight history retained.', 'cyan', 'Observer');
          return;
        }
        dispatch({ type: 'RESET_LIVE_UI' });
        const [dronesRes, alertsRes, statsRes] = await Promise.all([
          api.get('/api/drones'),
          api.get('/api/alerts'),
          api.get('/api/stats'),
        ]);
        dispatch({ type: 'WS_DRONES', payload: dronesRes });
        dispatch({ type: 'WS_ALERTS_SNAPSHOT', payload: alertsRes });
        dispatch({ type: 'WS_STATS', payload: statsRes });
        pushToast(
          'Backend database reset: alerts cleared and baseline drones restored.',
          'cyan',
          'System Reset'
        );
        return;
      } catch (err) {
        pushToast(err.message || 'Failed to reset backend.', 'red', 'Reset Error');
        return;
      }
    }

    dispatch({ type: 'RESET_DEMO' });
    pushToast(
      'All drones, flight paths, alerts, and trend charts restored to baseline.',
      'cyan',
      'Demo Reset'
    );
  }, [pushToast]);

  const fetchDroneDetail = useCallback(async (droneId) => {
    if (modeRef.current !== 'live' || !droneId) return null;
    try {
      const detail = await api.get(`/api/drones/${encodeURIComponent(droneId)}`);
      dispatch({
        type: 'SET_DRONE_DETAIL_CACHE',
        payload: {
          droneId: detail.id,
          flightPath: detail.flight_path,
          telemetryHistory: detail.telemetry_history,
        },
      });
      return adaptDrone(detail);
    } catch {
      return null;
    }
  }, []);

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
      isLiveBackend: state.connectionMode === 'live',
      metrics,
      tickSimulation,
      toggleSimulation,
      updateAlertStatus,
      triggerScenario,
      resetDemo,
      fetchDroneDetail,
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
      fetchDroneDetail,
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
