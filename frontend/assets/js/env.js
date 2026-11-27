// API origin. The backend serves the site too, so same-origin works everywhere except
// the Firebase static host, which has no backend of its own.
window.SAMACHAR_API_URL = /^(samachar-news-2026\.web\.app|samachar-news-2026\.firebaseapp\.com)$/.test(location.hostname)
  ? 'https://samachar-api-production.up.railway.app'
  : '';
