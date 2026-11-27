// API origin. The backend serves the site on the same origin in production.
window.SAMACHAR_API_URL = '';

window.getSamacharApiBase = function getSamacharApiBase() {
  if (window.SAMACHAR_API_URL) return window.SAMACHAR_API_URL;
  const stored = localStorage.getItem('samachar_api_url');
  if (stored) return stored;
  const isLocalDev =
    window.location.port === '5173' ||
    window.location.hostname === 'localhost' ||
    window.location.hostname === '127.0.0.1';
  return isLocalDev ? 'http://localhost:8000' : '';
};
