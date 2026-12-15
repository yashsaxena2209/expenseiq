/** Where to go after signing in: the page the user originally asked for, if it's an in-app path. */
export function postLoginPath(location, fallback = '/dashboard') {
  const from = location?.state?.from;
  // Only same-site paths; "//evil.com" or "https://..." would leave the app.
  if (typeof from === 'string' && from.startsWith('/') && !from.startsWith('//') && !from.startsWith('/\\')) {
    return from;
  }
  return fallback;
}
