const DEFAULT_API_BASE = 'http://localhost:8000';

export function getApiBaseUrl() {
  const configured = import.meta.env.VITE_API_URL;
  return (configured ? String(configured) : DEFAULT_API_BASE).replace(/\/+$/, '');
}

export function getWsUrl() {
  const httpBase = getApiBaseUrl();
  const wsBase = httpBase.replace(/^http/i, 'ws');
  return `${wsBase}/ws`;
}

async function request(path, options = {}) {
  const url = `${getApiBaseUrl()}${path}`;
  const headers = {
    Accept: 'application/json',
    ...(options.body ? { 'Content-Type': 'application/json' } : {}),
    ...(options.headers || {}),
  };

  const response = await fetch(url, { ...options, headers });
  const text = await response.text();
  let data = null;
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = { detail: text };
    }
  }

  if (!response.ok) {
    const message = data?.detail || `HTTP ${response.status} on ${path}`;
    const error = new Error(message);
    error.status = response.status;
    error.data = data;
    throw error;
  }

  return data;
}

export const api = {
  get: (path) => request(path, { method: 'GET' }),
  post: (path, body) =>
    request(path, {
      method: 'POST',
      body: body !== undefined ? JSON.stringify(body) : undefined,
    }),
  patch: (path, body) =>
    request(path, {
      method: 'PATCH',
      body: JSON.stringify(body),
    }),
};
