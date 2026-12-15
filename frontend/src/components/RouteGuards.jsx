import { Navigate, Outlet, useLocation } from 'react-router';

import { useAuth } from '../hooks/useAuth.jsx';
import { postLoginPath } from '../utils/redirect.js';
import SessionUnavailable from './SessionUnavailable.jsx';
import { FullPageLoader } from './Spinner.jsx';

/** Signed-in users only; others go to /login and come back afterwards. */
export function RequireAuth() {
  const { status } = useAuth();
  const location = useLocation();
  if (status === 'loading') return <FullPageLoader />;
  if (status === 'unavailable') return <SessionUnavailable />;
  if (status !== 'authenticated') {
    return <Navigate to="/login" replace state={{ from: location.pathname + location.search }} />;
  }
  return <Outlet />;
}

/** Login and register pages: signed-in users go to the page they asked for, or the dashboard. */
export function PublicOnly() {
  const { status } = useAuth();
  const location = useLocation();
  if (status === 'loading') return <FullPageLoader />;
  if (status === 'unavailable') return <SessionUnavailable />;
  if (status === 'authenticated') return <Navigate to={postLoginPath(location)} replace />;
  return <Outlet />;
}
