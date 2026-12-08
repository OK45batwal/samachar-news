// API origin. The backend serves the site on the same origin in production,
// and Vite (port 5173) proxies /api requests to http://127.0.0.1:8000 in local dev.
window.SAMACHAR_API_URL = '';

window.getSamacharApiBase = function getSamacharApiBase() {
  if (window.SAMACHAR_API_URL) return window.SAMACHAR_API_URL;
  const stored = localStorage.getItem('samachar_api_url');
  if (stored) return stored;
  const isLocalStatic =
    (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1') &&
    window.location.port !== '5173' &&
    window.location.port !== '8000' &&
    window.location.port !== '';
  return isLocalStatic ? 'http://127.0.0.1:8000' : '';
};
