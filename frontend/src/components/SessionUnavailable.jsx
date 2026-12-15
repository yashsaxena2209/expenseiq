import { useState } from 'react';

import { useAuth } from '../hooks/useAuth.jsx';
import Alert from './Alert.jsx';
import AuthLayout from './AuthLayout.jsx';
import Button from './Button.jsx';

/** Shown when a saved session could not be checked (offline, rate-limited, server error). */
export default function SessionUnavailable() {
  const { error, retry, logout } = useAuth();
  const [signingOut, setSigningOut] = useState(false);

  return (
    <AuthLayout title="We couldn't restore your session" subtitle="You're still signed in. This is usually temporary.">
      <div className="space-y-5">
        <Alert>{error || 'The server could not be reached.'}</Alert>
        <div className="flex flex-col gap-3 sm:flex-row">
          <Button className="sm:flex-1" onClick={retry} autoFocus>
            Try again
          </Button>
          <Button
            variant="secondary"
            className="sm:flex-1"
            loading={signingOut}
            loadingText="Signing out…"
            onClick={async () => {
              setSigningOut(true);
              await logout();
            }}
          >
            Sign in again
          </Button>
        </div>
      </div>
    </AuthLayout>
  );
}
