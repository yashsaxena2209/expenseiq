import { tokenStore } from './tokenStore.js';

const BASE_URL = (import.meta.env.VITE_API_BASE_URL || '/api').replace(/\/$/, '');

/** Error thrown for any failed API call. `fieldErrors` maps field name -> message. */
export class ApiError extends Error {
  constructor(status, data) {
    super(messageFor(status, data));
    this.name = 'ApiError';
    this.status = status;
    this.data = data;
    this.fieldErrors = fieldErrorsFrom(data);
  }
}

function messageFor(status, data) {
  if (status === 0) return 'Cannot reach the server. Check your connection and try again.';
  if (status === 429) return 'Too many attempts. Please wait a minute and try again.';
  if (data && typeof data.detail === 'string') return data.detail;
  if (data && Array.isArray(data.non_field_errors)) return data.non_field_errors.join(' ');
  if (status >= 500) return 'Something went wrong on our side. Please try again.';
  if (status === 400) return 'Please fix the highlighted fields.';
  return 'The request could not be completed.';
}

function fieldErrorsFrom(data) {
  if (!data || typeof data !== 'object' || Array.isArray(data)) return {};
  const errors = {};
  for (const [field, value] of Object.entries(data)) {
    if (field === 'detail' || field === 'non_field_errors' || field === 'code') continue;
    errors[field] = Array.isArray(value) ? value.join(' ') : String(value);
  }
  return errors;
}

async function send(path, { method = 'GET', body, token, signal } = {}) {
  const headers = { Accept: 'application/json' };
  if (body !== undefined) headers['Content-Type'] = 'application/json';
  if (token) headers.Authorization = `Bearer ${token}`;

  let response;
  try {
    response = await fetch(`${BASE_URL}${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
      signal,
    });
  } catch (error) {
    if (error.name === 'AbortError') throw error;
    throw new ApiError(0, null);
  }

  let data = null;
  if (response.status !== 204 && response.status !== 205) {
    const text = await response.text();
    if (text) {
      try {
        data = JSON.parse(text);
      } catch {
        data = null;
      }
    }
  }
  if (!response.ok) throw new ApiError(response.status, data);
  return data;
}

let refreshInFlight = null;

/**
 * Exchange the stored refresh token for a new token pair. Concurrent callers share one request,
 * because the backend rotates refresh tokens and rejects a reused one.
 */
export function refreshSession() {
  if (!refreshInFlight) {
    refreshInFlight = (async () => {
      const refresh = tokenStore.getRefresh();
      if (!refresh) throw new ApiError(401, { detail: 'Your session has ended. Please sign in again.' });
      try {
        const data = await send('/auth/refresh/', { method: 'POST', body: { refresh } });
        tokenStore.set(data.access, data.refresh);
        return data.access;
      } catch (error) {
        const latest = tokenStore.getRefresh();
        if (error.status === 401 && latest && latest !== refresh) {
          // Another tab rotated the token meanwhile; use the newer one.
          const data = await send('/auth/refresh/', { method: 'POST', body: { refresh: latest } });
          tokenStore.set(data.access, data.refresh);
          return data.access;
        }
        if (error.status === 401 || error.status === 400) tokenStore.clear();
        throw error;
      }
    })().finally(() => {
      refreshInFlight = null;
    });
  }
  return refreshInFlight;
}

/** Call a public endpoint (no token). */
export function publicRequest(path, options) {
  return send(path, options);
}

/** Call an authenticated endpoint, refreshing the access token once if it has expired. */
export async function apiRequest(path, options = {}) {
  let token = tokenStore.getAccess();
  if (!token) token = await refreshSession();
  try {
    return await send(path, { ...options, token });
  } catch (error) {
    if (error.status !== 401 || !tokenStore.getRefresh()) throw error;
    token = await refreshSession();
    return send(path, { ...options, token });
  }
}
