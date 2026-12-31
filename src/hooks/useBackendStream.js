import { useEffect, useRef } from 'react';
import { getWsUrl } from '../services/api';

const MAX_BACKOFF_MS = 10_000;
const BASE_BACKOFF_MS = 1_200;

/**
 * Connects to the FastAPI WebSocket (/ws) with automatic reconnect & exponential backoff.
 * Handles backend message types:
 *   drones, alerts_snapshot, flight_paths, stats, status, alert, alert_update
 */
export function useBackendStream({ onMessage, onStateChange }) {
  const onMessageRef = useRef(onMessage);
  const onStateChangeRef = useRef(onStateChange);

  useEffect(() => {
    onMessageRef.current = onMessage;
    onStateChangeRef.current = onStateChange;
  }, [onMessage, onStateChange]);

  useEffect(() => {
    if (import.meta.env.VITE_X500_REPLAY === '1') return;
    let cancelled = false;
    let ws = null;
    let reconnectTimer = null;
    let attempt = 0;

    function scheduleReconnect() {
      if (cancelled) return;
      const delay = Math.min(MAX_BACKOFF_MS, BASE_BACKOFF_MS * 2 ** Math.min(attempt, 4));
      attempt += 1;
      reconnectTimer = window.setTimeout(connect, delay);
    }

    function connect() {
      if (cancelled) return;
      try {
        ws = new WebSocket(getWsUrl());
      } catch {
        onStateChangeRef.current?.('disconnected');
        scheduleReconnect();
        return;
      }

      ws.onopen = () => {
        if (cancelled) {
          ws.close();
          return;
        }
        attempt = 0;
        onStateChangeRef.current?.('connected');
      };

      ws.onmessage = (event) => {
        if (cancelled) return;
        try {
          const parsed = JSON.parse(event.data);
          if (parsed && parsed.type) {
            onMessageRef.current?.(parsed.type, parsed.data);
          }
        } catch {
          // Ignore malformed WS frames cleanly
        }
      };

      ws.onerror = () => {
        // onclose always follows and handles reconnect
      };

      ws.onclose = () => {
        if (cancelled) return;
        onStateChangeRef.current?.('disconnected');
        scheduleReconnect();
      };
    }

    connect();

    return () => {
      cancelled = true;
      if (reconnectTimer !== null) {
        window.clearTimeout(reconnectTimer);
      }
      if (ws && (ws.readyState === WebSocket.OPEN || ws.readyState === WebSocket.CONNECTING)) {
        ws.close();
      }
    };
  }, []);
}
