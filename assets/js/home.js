// Home page: render current-month holidays and the most recent BRS News
// articles from the JSON dump. Keep it dependency-free.

(async () => {
  const monthIdx = new Date().getMonth() + 1; // 1..12

  const [holidays, articles] = await Promise.all([
    fetch('assets/data/holidays.json').then(r => r.json()),
    fetch('assets/data/articles.json').then(r => r.json()),
  ]);

  // --- holidays in current month --------------------------------------------
  const monthHolidays = holidays
    .filter(h => Number(h.month) === monthIdx)
    .sort((a, b) => (Number(a.day) || 0) - (Number(b.day) || 0));

  const holidaysEl = document.getElementById('holidays-list');
  if (monthHolidays.length === 0) {
    holidaysEl.innerHTML = '<p>No holidays this month.</p>';
  } else {
    holidaysEl.innerHTML = monthHolidays.map(h => `
      <div class="holiday">
        <div>
          <span class="holiday-title">${escapeHTML(h.title || '')}</span>
          ${h.day ? ` <span class="holiday-date">— ${monthName(monthIdx)} ${h.day}</span>` : ''}
        </div>
        ${h.description ? `<p>${stripPTags(h.description)}</p>` : ''}
      </div>
    `).join('');
  }

  // --- recent active articles ----------------------------------------------
  const recent = articles
    .filter(a => (a.state || '').toLowerCase() === 'active')
    .sort((a, b) => String(b.created_at).localeCompare(String(a.created_at)))
    .slice(0, 5);

  const newsEl = document.getElementById('news-list');
  if (recent.length === 0) {
    newsEl.innerHTML = '<p>No articles yet.</p>';
  } else {
    newsEl.innerHTML = recent.map(a => `
      <div class="article">
        <a class="article-title" href="${a.url ? escapeAttr(a.url) : '#'}"
           ${a.url ? 'target="_blank" rel="noopener"' : ''}>
          ${escapeHTML(a.title || 'Untitled')}
        </a>
        ${a.description ? `<p>${stripPTags(a.description)}</p>` : ''}
      </div>
    `).join('');
  }
})();

function escapeHTML(s) {
  return String(s).replace(/[&<>"']/g, c => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
  }[c]));
}
function escapeAttr(s) { return escapeHTML(s); }
function stripPTags(s) {
  // The dump's description fields are simple_format()-wrapped HTML.
  // Trust them, but unwrap the outer <p> so we don't double-pad.
  return String(s).trim().replace(/^<p>/, '').replace(/<\/p>\s*$/, '');
}
function monthName(m) {
  return ['January','February','March','April','May','June',
          'July','August','September','October','November','December'][m - 1];
}
