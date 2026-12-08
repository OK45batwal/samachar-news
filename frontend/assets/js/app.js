// Samachar Core Application Utilities & Components

function sanitize(str) {
  if (!str) return '';
  // Decode feed entities (e.g. &nbsp;) before escaping, so they render as text, not literals.
  const decoder = document.createElement('textarea');
  decoder.innerHTML = String(str);
  const div = document.createElement('div');
  div.textContent = decoder.value;
  // Escape quotes too so the result is safe inside HTML attributes.
  return div.innerHTML.replace(/"/g, '&quot;').replace(/'/g, '&#39;');
}

function safeUrl(url) {
  if (!url) return '';
  try {
    const parsed = new URL(url, window.location.origin);
    return parsed.protocol === 'http:' || parsed.protocol === 'https:' ? parsed.href : '';
  } catch (_) {
    return '';
  }
}

function timeAgo(dateString) {
  if (!dateString) return 'Today';
  let dateStr = dateString;
  if (typeof dateStr === 'string' && !dateStr.endsWith('Z') && !dateStr.includes('+') && !dateStr.includes('GMT')) {
    dateStr += 'Z';
  }
  const now = new Date();
  const past = new Date(dateStr);
  const diffSec = Math.floor((now - past) / 1000);

  if (isNaN(diffSec) || diffSec <= 60) return 'Just now';
  if (diffSec < 3600) return `${Math.floor(diffSec / 60)}m ago`;
  if (diffSec < 86400) return `${Math.floor(diffSec / 3600)}h ago`;
  if (now.toDateString() === past.toDateString()) return 'Today';
  const days = Math.floor(diffSec / 86400);
  return days === 1 ? 'Yesterday' : `${days}d ago`;
}

function renderFeedError(container, message, retry) {
  if (!container) return;
  container.innerHTML = `
    <div class="card feed-state" style="grid-column: 1 / -1;">
      <h3 class="heading-sm mb-2">This feed could not load</h3>
      <p class="text-sm text-secondary mb-4">${sanitize(message || 'The news service did not respond.')}</p>
      <button type="button" class="btn btn-secondary btn-sm feed-retry">Try again</button>
    </div>
  `;
  container.querySelector('.feed-retry')?.addEventListener('click', retry);
}

function renderEmptyState(container, options = {}) {
  if (!container) return;
  const {
    isSearch = false,
    query = '',
    title,
    description,
    actionLabel,
    actionHref,
    onReset,
    resetLabel = 'Clear filters'
  } = options;

  const resolvedTitle = title || (isSearch
    ? (query ? `No stories match "${query}"` : 'No matching stories found')
    : 'Nothing here yet');
  const resolvedDesc = description || (isSearch
    ? 'Try different keywords, check your spelling, or clear active filters.'
    : 'Stories and updates will appear here once available.');
  const resolvedActionLabel = actionLabel !== undefined ? actionLabel : (isSearch ? '' : 'Browse Top Stories');
  const resolvedActionHref = actionHref !== undefined ? actionHref : (isSearch ? '' : '/home.html');

  const safeHref = resolvedActionHref
    ? (resolvedActionHref.startsWith('/') ? sanitize(resolvedActionHref) : (safeUrl(resolvedActionHref) || '/home.html'))
    : '';
  const actionHtml = safeHref && resolvedActionLabel
    ? `<a href="${safeHref}" class="btn btn-primary btn-sm">${sanitize(resolvedActionLabel)} &rarr;</a>`
    : '';
  const resetHtml = typeof onReset === 'function'
    ? `<button type="button" class="btn btn-secondary btn-sm empty-state-reset">${sanitize(resetLabel)}</button>`
    : '';

  container.innerHTML = `
    <div class="card feed-state p-12 text-center w-full" style="grid-column: 1 / -1; background: var(--bg-surface-1); border-color: var(--border-light);">
      <h2 class="heading-md mb-2">${sanitize(resolvedTitle)}</h2>
      <p class="text-xs text-secondary mb-6" style="max-width: 440px; margin-left: auto; margin-right: auto;">${sanitize(resolvedDesc)}</p>
      <div class="flex items-center justify-center gap-3" style="flex-wrap: wrap;">
        ${resetHtml}
        ${actionHtml}
      </div>
    </div>
  `;

  if (typeof onReset === 'function') {
    container.querySelector('.empty-state-reset')?.addEventListener('click', onReset);
  }
}
window.renderEmptyState = renderEmptyState;

function showToast(message, type = 'info') {
  let container = document.getElementById('toastContainer');
  if (!container) {
    container = document.createElement('div');
    container.id = 'toastContainer';
    container.className = 'toast-container';
    container.setAttribute('role', 'status');
    container.setAttribute('aria-live', 'polite');
    document.body.appendChild(container);
  }

  const mobileNav = document.querySelector('.mobile-bottom-nav');
  const mobileNavHeight = mobileNav ? mobileNav.getBoundingClientRect().height : 0;
  if (mobileNavHeight > 0 || window.innerWidth <= 768) {
    const offset = Math.max(74, Math.ceil(mobileNavHeight) + 16);
    container.style.bottom = `calc(${offset}px + env(safe-area-inset-bottom, 0px))`;
  } else {
    container.style.bottom = '';
  }

  while (container.children.length >= 2 && container.firstElementChild) {
    container.removeChild(container.firstElementChild);
  }

  const toast = document.createElement('div');
  toast.className = 'toast';
  toast.style.display = 'flex';
  toast.style.alignItems = 'center';
  toast.style.justifyContent = 'space-between';
  toast.style.gap = '12px';
  if (type === 'success') toast.style.borderLeft = '4px solid var(--accent)';
  if (type === 'error') toast.style.borderLeft = '4px solid var(--disputed)';

  const msgEl = document.createElement('span');
  msgEl.className = 'toast-message';
  msgEl.style.flex = '1';
  msgEl.textContent = message;

  const closeBtn = document.createElement('button');
  closeBtn.type = 'button';
  closeBtn.className = 'toast-close';
  closeBtn.setAttribute('aria-label', 'Dismiss notification');
  closeBtn.setAttribute('title', 'Dismiss notification');
  closeBtn.textContent = '×';
  closeBtn.style.cssText = 'background:transparent;border:none;color:var(--text-muted);font-size:16px;line-height:1;cursor:pointer;padding:2px 6px;flex-shrink:0;border-radius:4px;';

  let dismissed = false;
  let autoDismissTimer = null;
  const dismissToast = () => {
    if (dismissed) return;
    dismissed = true;
    clearTimeout(autoDismissTimer);
    toast.style.opacity = '0';
    toast.style.transform = 'translate3d(0, 12px, 0) scale(0.96)';
    setTimeout(() => toast.remove(), 300);
  };

  closeBtn.addEventListener('click', dismissToast);

  toast.appendChild(msgEl);
  toast.appendChild(closeBtn);
  container.appendChild(toast);

  autoDismissTimer = setTimeout(dismissToast, 3500);
}
window.showToast = showToast;

const TOPIC_PHOTO_POOLS = {
  'oil_energy': [
    'https://images.unsplash.com/photo-1518241353330-0f7941c2d9b5?auto=format&fit=crop&w=800&q=80',
    'https://images.unsplash.com/photo-1473341304170-971dccb5ac1e?auto=format&fit=crop&w=800&q=80',
    'https://images.unsplash.com/photo-1497435334941-8c899ee9e8e9?auto=format&fit=crop&w=800&q=80',
    'https://images.unsplash.com/photo-1509391365360-2e959784a276?auto=format&fit=crop&w=800&q=80',
  ],
  'politics_diplomacy': [
    'https://images.unsplash.com/photo-1541872703-74c5e44368f9?auto=format&fit=crop&w=800&q=80',
    'https://images.unsplash.com/photo-1540910419892-4a36d2c3266c?auto=format&fit=crop&w=800&q=80',
    'https://images.unsplash.com/photo-1529107386315-e1a2ed48a620?auto=format&fit=crop&w=800&q=80',
    'https://images.unsplash.com/photo-1577495508048-b635879837f1?auto=format&fit=crop&w=800&q=80',
  ],
  'crime_justice': [
    'https://images.unsplash.com/photo-1589829545856-d10d557cf95f?auto=format&fit=crop&w=800&q=80',
    'https://images.unsplash.com/photo-1505664194779-8beaceb93744?auto=format&fit=crop&w=800&q=80',
    'https://images.unsplash.com/photo-1453873531674-2151101a6648?auto=format&fit=crop&w=800&q=80',
  ],
  'technology': [
    'https://images.unsplash.com/photo-1518770660439-4636190af475?auto=format&fit=crop&w=800&q=80',
    'https://images.unsplash.com/photo-1677442136019-21780efad99a?auto=format&fit=crop&w=800&q=80',
    'https://images.unsplash.com/photo-1550751827-4bd374c3f58b?auto=format&fit=crop&w=800&q=80',
    'https://images.unsplash.com/photo-1526374965328-7f61d4dc18c5?auto=format&fit=crop&w=800&q=80',
  ],
  'business': [
    'https://images.unsplash.com/photo-1611974789855-9c2a0a7236a3?auto=format&fit=crop&w=800&q=80',
    'https://images.unsplash.com/photo-1486406146926-c627a92ad1ab?auto=format&fit=crop&w=800&q=80',
    'https://images.unsplash.com/photo-1590283603385-17ffb3a7f29f?auto=format&fit=crop&w=800&q=80',
  ],
  'science': [
    'https://images.unsplash.com/photo-1451187580459-43490279c0fa?auto=format&fit=crop&w=800&q=80',
    'https://images.unsplash.com/photo-1507668077129-56e32842fceb?auto=format&fit=crop&w=800&q=80',
    'https://images.unsplash.com/photo-1446776811953-b23d57bd21aa?auto=format&fit=crop&w=800&q=80',
  ],
  'health': [
    'https://images.unsplash.com/photo-1584515979956-d9f6e5d09982?auto=format&fit=crop&w=800&q=80',
    'https://images.unsplash.com/photo-1532938911079-1b06ac7ceec7?auto=format&fit=crop&w=800&q=80',
    'https://images.unsplash.com/photo-1576091160550-2173dba999ef?auto=format&fit=crop&w=800&q=80',
  ],
  'sports': [
    'https://images.unsplash.com/photo-1461896836934-ffe607ba8211?auto=format&fit=crop&w=800&q=80',
    'https://images.unsplash.com/photo-1508098682722-e99c43a406b2?auto=format&fit=crop&w=800&q=80',
    'https://images.unsplash.com/photo-1540747913346-19e32dc3e97e?auto=format&fit=crop&w=800&q=80',
  ],
  'india': [
    'https://images.unsplash.com/photo-1524492412937-b28074a5d7da?auto=format&fit=crop&w=800&q=80',
    'https://images.unsplash.com/photo-1532375810709-75b1da00537c?auto=format&fit=crop&w=800&q=80',
    'https://images.unsplash.com/photo-1567157577867-05ccb1388e66?auto=format&fit=crop&w=800&q=80',
  ],
  'entertainment': [
    'https://images.unsplash.com/photo-1489599849927-2ee91cede3ba?auto=format&fit=crop&w=800&q=80',
    'https://images.unsplash.com/photo-1514525253161-7a46d19cd819?auto=format&fit=crop&w=800&q=80',
  ],
  'world': [
    'https://images.unsplash.com/photo-1526778548025-fa2f459cd5c1?auto=format&fit=crop&w=800&q=80',
    'https://images.unsplash.com/photo-1486406146926-c627a92ad1ab?auto=format&fit=crop&w=800&q=80',
    'https://images.unsplash.com/photo-1504711434969-e33886168f5c?auto=format&fit=crop&w=800&q=80',
    'https://images.unsplash.com/photo-1529107386315-e1a2ed48a620?auto=format&fit=crop&w=800&q=80',
  ],
};

function getCategoryDefaultImage(catName, articleTitle = '') {
  const text = `${articleTitle} ${catName || ''}`.toLowerCase();
  let pool = null;

  if (/\b(oil|crude|petroleum|pipeline|gas|fumes|fuel|refinery)\b/.test(text)) {
    pool = TOPIC_PHOTO_POOLS['oil_energy'];
  } else if (/\b(election|parliament|vote|voter|far right|afd|coalition|politics|minister|diplomat|treaty|summit|senate|congress)\b/.test(text)) {
    pool = TOPIC_PHOTO_POOLS['politics_diplomacy'];
  } else if (/\b(court|police|investigat|thief|thieves|arrest|crime|trial|judge|illegal|prosecut)\b/.test(text)) {
    pool = TOPIC_PHOTO_POOLS['crime_justice'];
  } else if (/\b(space|nasa|planet|astronomy|physics|telescope|quantum|lab|dna)\b/.test(text)) {
    pool = TOPIC_PHOTO_POOLS['science'];
  } else if (/\b(ai|artificial intelligence|chip|semiconductor|cyber|software|robot|nvidia|apple|google|meta)\b/.test(text)) {
    pool = TOPIC_PHOTO_POOLS['technology'];
  } else if (/\b(market|stock|inflation|economy|bank|gdp|trade|fed|tariff|invest)\b/.test(text)) {
    pool = TOPIC_PHOTO_POOLS['business'];
  } else if (/\b(health|cancer|hospital|virus|vaccine|disease|medical|doctor|clinical)\b/.test(text)) {
    pool = TOPIC_PHOTO_POOLS['health'];
  } else if (/\b(cricket|football|soccer|olympic|fifa|tennis|match|championship|tournament)\b/.test(text)) {
    pool = TOPIC_PHOTO_POOLS['sports'];
  } else if (/\b(india|delhi|mumbai|modi|bengaluru|isro)\b/.test(text)) {
    pool = TOPIC_PHOTO_POOLS['india'];
  } else if (/\b(movie|film|cinema|hollywood|bollywood|music|oscar|concert|actor)\b/.test(text)) {
    pool = TOPIC_PHOTO_POOLS['entertainment'];
  }

  if (!pool) {
    const slug = (catName || 'world').toLowerCase().trim();
    pool = TOPIC_PHOTO_POOLS[slug] || TOPIC_PHOTO_POOLS['world'];
  }

  const hashSeed = articleTitle || catName || 'news';
  let hash = 0;
  for (let i = 0; i < hashSeed.length; i++) {
    hash = (hash + hashSeed.charCodeAt(i)) % pool.length;
  }
  return pool[hash];
}
window.getCategoryDefaultImage = getCategoryDefaultImage;

function getTruthBadge(article) {
  const credScore = Number(article.credibility_score) || 0;
  const status = article.fact_check_status || 'verified';
  const score = credScore ? `${credScore}% ` : '';
  if (status === 'corroborated' || (credScore >= 75 && credScore < 85)) {
    return { badgeClass: 'badge-corroborated', badgeLabel: `${score}CORROBORATED` };
  }
  if (status === 'developing' || (credScore >= 55 && credScore < 75)) {
    return { badgeClass: 'badge-developing', badgeLabel: `${score}DEVELOPING` };
  }
  if (status === 'disputed' || credScore < 55) {
    return { badgeClass: 'badge-disputed', badgeLabel: `${score}UNVERIFIED` };
  }
  return { badgeClass: 'badge-verified', badgeLabel: `${score}VERIFIED` };
}

function getStoryStatusText(article) {
  const credScore = Number(article.credibility_score) || 0;
  const status = article.fact_check_status || 'verified';
  if (status === 'corroborated' || (credScore >= 75 && credScore < 85)) {
    return 'Corroborated';
  }
  if (status === 'developing' || (credScore >= 55 && credScore < 75)) {
    return 'Developing';
  }
  if (status === 'disputed' || credScore < 55) {
    return 'Unverified';
  }
  return 'Verified';
}
window.getStoryStatusText = getStoryStatusText;

// News Card Builder with precise alignment
function renderNewsCard(article, indexOrOptions) {
  const isLead = indexOrOptions === 0 || indexOrOptions === true || Boolean(indexOrOptions && indexOrOptions.isLead);
  const safeId = Number.isFinite(Number(article.id)) ? Number(article.id) : 0;
  const safeTitle = sanitize(article.title);
  const safeSummary = sanitize(article.summary || '');
  const safeSource = sanitize(article.source?.name || article.source_name || 'News Wire');
  const safeCat = sanitize(article.category?.name || article.category_name || 'Top News');
  const timeStr = timeAgo(article.published_at);
  const fallbackImg = getCategoryDefaultImage(article.category?.name || article.category_name, article.title);
  const imgUrl = safeUrl(article.image_url) || fallbackImg;
  const sourceUrl = safeUrl(article.source_url);
  const statusText = getStoryStatusText(article);

  const sourceLinkHtml = sourceUrl
    ? `<a href="${sourceUrl}" target="_blank" rel="noopener noreferrer" class="card-source-link hover-accent" title="Open source wire article: ${safeSource}"><span>${safeSource}</span><svg width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6M15 3h6v6M10 14L21 3"/></svg></a>`
    : `<span class="text-xs text-muted font-medium">${safeSource}</span>`;

  const imgAttrs = isLead
    ? 'width="1200" height="675" fetchpriority="high" decoding="async"'
    : 'loading="lazy" decoding="async"';

  return `
    <article class="story-row" id="article-${safeId}">
      <div class="story-row-main">
        <div class="story-row-kicker">
          <span>${safeCat}</span>
        </div>
        <h3 class="story-row-title"><a href="/article/${safeId}">${safeTitle}</a></h3>
        <p class="story-row-summary">${safeSummary}</p>
        <div class="story-row-foot">
          <div class="story-meta flex items-center gap-2 flex-wrap">
            ${sourceLinkHtml}
            <span class="dot" aria-hidden="true">&middot;</span>
            <span>${timeStr}</span>
            <span class="dot" aria-hidden="true">&middot;</span>
            <span>${statusText}</span>
          </div>
          <div class="story-row-actions">
            <button onclick="handleSaveBookmark(${safeId}, this)" class="btn btn-ghost btn-sm btn-icon bookmark-trigger-btn" title="Save Bookmark" aria-label="Save bookmark">
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="m19 21-7-4-7 4V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v16z"/></svg>
            </button>
            <a href="/article/${safeId}" class="btn btn-ghost btn-sm">Read &rarr;</a>
          </div>
        </div>
      </div>
      <a href="/article/${safeId}" class="story-row-thumb" tabindex="-1" aria-hidden="true">
        <img src="${imgUrl}" alt="${safeTitle}" ${imgAttrs} referrerpolicy="no-referrer" onerror="this.onerror=null;this.src='${fallbackImg}'" />
      </a>
    </article>
  `;
}

async function handleSaveBookmark(articleId, btnEl) {
  let user = null;
  try {
    if (typeof getUser === 'function') user = getUser();
    else {
      const raw = localStorage.getItem('samachar_user');
      user = raw ? JSON.parse(raw) : null;
    }
  } catch (_) {}

  if (!user && !localStorage.getItem('samachar_token')) {
    showToast('Sign in to save stories to your archive.', 'error');
    setTimeout(() => { 
      const ret = encodeURIComponent(window.location.pathname + window.location.search);
      window.location.href = `/login.html?redirect=${ret}`; 
    }, 800);
    return;
  }

  if (btnEl) {
    btnEl.classList.add('bookmarked');
    btnEl.style.color = 'var(--accent)';
    setTimeout(() => { btnEl.classList.remove('bookmarked'); }, 400);
  }

  try {
    if (typeof createBookmark !== 'function') {
      throw new Error('Bookmark service unavailable.');
    }
    await createBookmark(articleId);
    showToast('Story saved to bookmarks.', 'success');
  } catch (err) {
    showToast(err.message || 'Could not save bookmark.', 'error');
  }
}

// Real-Time Live Wire & Firestore Sync Controller
let _latestStoryTracker = { id: null, publishedAt: null, pendingCount: 0 };
let _liveStoryPillEl = null;

function setLatestStoryTracker(articles) {
  if (!articles || !articles.length) return;
  const first = articles[0];
  _latestStoryTracker.id = first.id;
  _latestStoryTracker.publishedAt = new Date(first.published_at || Date.now()).getTime();
  _latestStoryTracker.pendingCount = 0;
  hideLiveStoriesPill();
}
window.setLatestStoryTracker = setLatestStoryTracker;

function showLiveStoriesPill(count, onRefreshCallback) {
  if (!_liveStoryPillEl) {
    _liveStoryPillEl = document.createElement('div');
    _liveStoryPillEl.id = 'liveNewStoriesPill';
    _liveStoryPillEl.className = 'live-stories-pill';
    _liveStoryPillEl.innerHTML = `
      <span id="livePillText">1 new story available</span>
      <span class="live-pill-action">Refresh</span>
    `;
    document.body.appendChild(_liveStoryPillEl);
  }

  const label = count > 1 ? `${count} new stories available` : '1 new story available';
  const textEl = _liveStoryPillEl.querySelector('#livePillText');
  if (textEl) textEl.textContent = label;

  _liveStoryPillEl.onclick = () => {
    hideLiveStoriesPill();
    window.scrollTo({ top: 0, behavior: 'smooth' });
    if (typeof onRefreshCallback === 'function') {
      onRefreshCallback();
    }
  };

  _liveStoryPillEl.classList.add('visible');
}

function hideLiveStoriesPill() {
  if (_liveStoryPillEl) {
    _liveStoryPillEl.classList.remove('visible');
  }
}

function initLiveStoryListener(onRefreshCallback) {
  // 1. WebSocket Live Wire Push
  if (typeof initNewsWebSocket === 'function') {
    initNewsWebSocket((msg) => {
      if (msg && (msg.type === 'new_article' || msg.type === 'breaking_news')) {
        _latestStoryTracker.pendingCount += 1;
        showLiveStoriesPill(_latestStoryTracker.pendingCount, onRefreshCallback);
      }
    });
  }

  // 2. Cloud Firestore Real-Time Listener (if Firebase SDK is loaded)
  try {
    if (typeof firebase !== 'undefined' && firebase.apps && firebase.apps.length && firebase.firestore) {
      const db = firebase.firestore();
      db.collection('articles')
        .orderBy('published_at', 'desc')
        .limit(5)
        .onSnapshot((snapshot) => {
          let newDocs = 0;
          snapshot.docChanges().forEach((change) => {
            if (change.type === 'added') {
              const data = change.doc.data();
              const pubTime = new Date(data.published_at || 0).getTime();
              if (_latestStoryTracker.publishedAt && pubTime > _latestStoryTracker.publishedAt) {
                newDocs++;
              }
            }
          });
          if (newDocs > 0) {
            _latestStoryTracker.pendingCount += newDocs;
            showLiveStoriesPill(_latestStoryTracker.pendingCount, onRefreshCallback);
          }
        }, () => {});
    }
  } catch (_) {}

  // 3. Resilient Background Dataset Check (every 60s)
  setInterval(async () => {
    try {
      const res = await fetch(`/assets/data/news.json?t=${Date.now()}`, { cache: 'no-store' });
      if (!res.ok) return;
      const latestDataset = await res.json();
      if (!latestDataset || !latestDataset.length) return;

      if (_latestStoryTracker.publishedAt) {
        let count = 0;
        for (const item of latestDataset) {
          const itemTime = new Date(item.published_at || 0).getTime();
          if (itemTime > _latestStoryTracker.publishedAt && item.id !== _latestStoryTracker.id) {
            count++;
          }
        }
        if (count > 0 && count !== _latestStoryTracker.pendingCount) {
          _latestStoryTracker.pendingCount = count;
          showLiveStoriesPill(count, onRefreshCallback);
        }
      }
    } catch (_) {}
  }, 60000);
}
window.initLiveStoryListener = initLiveStoryListener;

