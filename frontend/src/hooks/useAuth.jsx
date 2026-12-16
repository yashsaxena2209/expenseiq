import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';

import * as authService from '../services/auth.js';
import { tokenStore } from '../services/tokenStore.js';

const AuthContext = createContext(null);

// Failures that say nothing about whether the saved session is valid: offline, rate-limited, server error.
function isTransient(error) {
  return error?.status === 0 || error?.status === 429 || error?.status >= 500;
}

/**
 * status: 'loading' while restoring a saved session, then 'authenticated' or 'anonymous'.
 * 'unavailable' means the restore could not reach a verdict (see isTransient); the saved session is
 * kept so the user can retry instead of being sent to the login page.
 */
export function AuthProvider({ children }) {
  const [state, setState] = useState(() => ({
    status: tokenStore.getRefresh() ? 'loading' : 'anonymous',
    user: null,
    error: '',
  }));
  const [attempt, setAttempt] = useState(0);

  // Restore the session from the saved refresh token on first load (and on each retry).
  useEffect(() => {
    if (!tokenStore.getRefresh()) return undefined;
    let active = true;
    authService
      .fetchCurrentUser()
      .then((user) => active && setState({ status: 'authenticated', user, error: '' }))
      .catch((error) => {
        if (!active) return;
        if (isTransient(error) && tokenStore.getRefresh()) {
          setState({ status: 'unavailable', user: null, error: error.message });
        } else {
          setState({ status: 'anonymous', user: null, error: '' });
        }
      });
    return () => {
      active = false;
    };
  }, [attempt]);

  const retry = useCallback(() => {
    setState({ status: 'loading', user: null, error: '' });
    setAttempt((n) => n + 1);
  }, []);

  // Sign out here if tokens are cleared (expired session, or signed out in another tab).
  useEffect(
    () =>
      tokenStore.subscribe(() => {
        if (!tokenStore.getRefresh()) setState({ status: 'anonymous', user: null, error: '' });
      }),
    [],
  );

  const login = useCallback(async (credentials) => {
    const user = await authService.login(credentials);
    setState({ status: 'authenticated', user, error: '' });
    return user;
  }, []);

  const register = useCallback(async (details) => {
    const user = await authService.register(details);
    setState({ status: 'authenticated', user, error: '' });
    return user;
  }, []);

  const logout = useCallback(async () => {
    await authService.logout();
    setState({ status: 'anonymous', user: null, error: '' });
  }, []);

  // Account changes that return the updated user keep the session and refresh the shown details.
  const setUser = useCallback((user) => setState({ status: 'authenticated', user, error: '' }), []);

  const account = useMemo(
    () => ({
      updateProfile: async (details) => setUser(await authService.updateProfile(details)),
      changeEmail: async (details) => setUser(await authService.changeEmail(details)),
      changePassword: (details) => authService.changePassword(details),
      // Both end every session; clearing the tokens moves this tab to 'anonymous' (see subscribe above).
      signOutEverywhere: () => authService.signOutEverywhere(),
      deleteAccount: (details) => authService.deleteAccount(details),
      // Called after leaving protected pages, so the route guard doesn't redirect to /login first.
      endSession: () => authService.forgetSession(),
    }),
    [setUser],
  );

  const value = useMemo(
    () => ({ ...state, login, register, logout, retry, ...account }),
    [state, login, register, logout, retry, account],
  );
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error('useAuth must be used inside <AuthProvider>.');
  return context;
}
