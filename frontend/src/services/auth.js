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

/** Change first/last name. Returns the updated user. */
export function updateProfile({ firstName, lastName }) {
  return apiRequest('/auth/me/', { method: 'PATCH', body: { first_name: firstName, last_name: lastName } });
}

/** Change email (password-checked). Returns the updated user. */
export function changeEmail({ newEmail, currentPassword }) {
  return apiRequest('/auth/email/', {
    method: 'POST',
    body: { new_email: newEmail, current_password: currentPassword },
  });
}

/** Change password. Other sessions are signed out; this one gets fresh tokens. */
export async function changePassword({ currentPassword, newPassword }) {
  const data = await apiRequest('/auth/password/', {
    method: 'POST',
    body: { current_password: currentPassword, new_password: newPassword },
  });
  tokenStore.set(data.access, data.refresh);
}

/** Revoke every session of this account, including this one. */
export async function signOutEverywhere() {
  // Only clear locally once the server confirms: otherwise other devices would still be signed in.
  await apiRequest('/auth/sign-out-everywhere/', { method: 'POST' });
  tokenStore.clear();
}

/** Permanently delete the account (password-checked). The caller then ends the session with forgetSession(). */
export async function deleteAccount({ currentPassword }) {
  await apiRequest('/auth/delete-account/', { method: 'POST', body: { current_password: currentPassword } });
}

/** Forget this browser's tokens without calling the server (for when they are already revoked). */
export function forgetSession() {
  tokenStore.clear();
}
