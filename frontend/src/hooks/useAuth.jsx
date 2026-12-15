import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';

import * as authService from '../services/auth.js';
import { tokenStore } from '../services/tokenStore.js';

const AuthContext = createContext(null);

/** status: 'loading' while restoring a saved session, then 'authenticated' or 'anonymous'. */
export function AuthProvider({ children }) {
  const [state, setState] = useState(() => ({
    status: tokenStore.getRefresh() ? 'loading' : 'anonymous',
    user: null,
  }));

  // Restore the session from the saved refresh token on first load.
  useEffect(() => {
    if (!tokenStore.getRefresh()) return undefined;
    let active = true;
    authService
      .fetchCurrentUser()
      .then((user) => active && setState({ status: 'authenticated', user }))
      .catch(() => active && setState({ status: 'anonymous', user: null }));
    return () => {
      active = false;
    };
  }, []);

  // Sign out here if tokens are cleared (expired session, or signed out in another tab).
  useEffect(
    () =>
      tokenStore.subscribe(() => {
        if (!tokenStore.getRefresh()) setState({ status: 'anonymous', user: null });
      }),
    [],
  );

  const login = useCallback(async (credentials) => {
    const user = await authService.login(credentials);
    setState({ status: 'authenticated', user });
    return user;
  }, []);

  const register = useCallback(async (details) => {
    const user = await authService.register(details);
    setState({ status: 'authenticated', user });
    return user;
  }, []);

  const logout = useCallback(async () => {
    await authService.logout();
    setState({ status: 'anonymous', user: null });
  }, []);

  const value = useMemo(() => ({ ...state, login, register, logout }), [state, login, register, logout]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error('useAuth must be used inside <AuthProvider>.');
  return context;
}
