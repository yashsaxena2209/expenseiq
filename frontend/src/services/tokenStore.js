// Access token: memory only (gone on reload, 15 min lifetime).
// Refresh token: localStorage, so a reload or new tab can restore the session (1 day lifetime).
// Never render token values or bypass React's escaping (e.g. dangerouslySetInnerHTML):
// a script injected into the page could read localStorage.

const REFRESH_KEY = 'expenseiq.refresh';

let accessToken = null;
const listeners = new Set();

function notify() {
  listeners.forEach((listener) => listener());
}

function readRefresh() {
  try {
    return window.localStorage.getItem(REFRESH_KEY);
  } catch {
    return null; // storage disabled (e.g. strict privacy mode)
  }
}

export const tokenStore = {
  getAccess() {
    return accessToken;
  },

  getRefresh() {
    return readRefresh();
  },

  set(access, refresh) {
    accessToken = access;
    try {
      if (refresh) window.localStorage.setItem(REFRESH_KEY, refresh);
    } catch {
      // Without storage the session simply won't survive a reload.
    }
    notify();
  },

  clear() {
    accessToken = null;
    try {
      window.localStorage.removeItem(REFRESH_KEY);
    } catch {
      // ignore
    }
    notify();
  },

  /** Called when tokens change in this tab, or when another tab signs in or out. */
  subscribe(listener) {
    listeners.add(listener);
    const onStorage = (event) => {
      if (event.key === REFRESH_KEY) {
        if (!event.newValue) accessToken = null;
        listener();
      }
    };
    window.addEventListener('storage', onStorage);
    return () => {
      listeners.delete(listener);
      window.removeEventListener('storage', onStorage);
    };
  },
};
