import { apiRequest, publicRequest } from './api.js';
import { tokenStore } from './tokenStore.js';

export async function login({ email, password }) {
  const data = await publicRequest('/auth/login/', { method: 'POST', body: { email, password } });
  tokenStore.set(data.access, data.refresh);
  return data.user;
}

export async function register({ email, password, firstName, lastName }) {
  const data = await publicRequest('/auth/register/', {
    method: 'POST',
    body: { email, password, first_name: firstName, last_name: lastName },
  });
  tokenStore.set(data.access, data.refresh);
  return data.user;
}

export function fetchCurrentUser() {
  return apiRequest('/auth/me/');
}

/** Revoke the refresh token on the server, then forget both tokens locally either way. */
export async function logout() {
  const refresh = tokenStore.getRefresh();
  try {
    if (refresh) await apiRequest('/auth/logout/', { method: 'POST', body: { refresh } });
  } catch {
    // Server unreachable or token already invalid: signing out locally is still correct.
  } finally {
    tokenStore.clear();
  }
}
