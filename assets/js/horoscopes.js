// Horoscope rendering: reads the inlined sign→[{m, html}] map and shows a pick
// for the *current* month. The full dataset ships in the page, so the displayed
// horoscopes stay correct every month with no rebuild — the month is resolved
// here, in the visitor's browser, at view time. The re-roll button shuffles
// each card to a different random pick within the same (current) month.
(function () {
  const dataEl = document.getElementById('horoscopes-data');
  const grid = document.getElementById('horoscope-grid');
  const btn = document.getElementById('horoscope-reroll');
  if (!dataEl || !grid) return;

  let data;
  try {
    data = JSON.parse(dataEl.textContent || '{}');
  } catch (e) {
    console.error('horoscope-data parse failed', e);
    return;
  }

  const month = new Date().getMonth() + 1; // 1..12

  // Predictions for a sign in the current month; fall back to all months if a
  // month is ever empty so a card is never blank.
  function poolFor(sign) {
    const all = data[sign] || [];
    const hits = all.filter(p => p && p.m === month);
    const pool = hits.length ? hits : all;
    return pool.map(p => p.html);
  }

  function pickDifferent(list, current) {
    if (!list || list.length === 0) return current;
    if (list.length === 1) return list[0];
    let next = current;
    let tries = 0;
    while (next === current && tries++ < 50) {
      next = list[Math.floor(Math.random() * list.length)];
    }
    return next;
  }

  function fill(reroll) {
    const cards = grid.querySelectorAll('.horoscope-card');
    cards.forEach(card => {
      const sign = card.dataset.sign;
      const bodyEl = card.querySelector('.horoscope-text');
      if (!bodyEl) return;
      const pool = poolFor(sign);
      if (!pool.length) return;
      const current = bodyEl.innerHTML.trim();
      // On initial load, only swap in a current-month pick if the baked
      // fallback isn't already one of them; on re-roll, force a new pick.
      if (reroll) {
        bodyEl.innerHTML = pickDifferent(pool, current);
      } else if (!pool.includes(current)) {
        bodyEl.innerHTML = pool[Math.floor(Math.random() * pool.length)];
      }
    });
  }

  // Resolve the current month as soon as the script runs.
  fill(false);

  if (btn) {
    btn.addEventListener('click', () => {
      fill(true);
      btn.classList.add('rolling');
      setTimeout(() => btn.classList.remove('rolling'), 400);
    });
  }
})();
