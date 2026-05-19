// Horoscope re-roll: reads the inlined sign→[predictions] map and shuffles
// each card to a different random pick on button click.
(function () {
  const dataEl = document.getElementById('horoscopes-data');
  const grid = document.getElementById('horoscope-grid');
  const btn = document.getElementById('horoscope-reroll');
  if (!dataEl || !grid || !btn) return;

  let data;
  try {
    data = JSON.parse(dataEl.textContent || '{}');
  } catch (e) {
    console.error('horoscope-data parse failed', e);
    return;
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

  btn.addEventListener('click', () => {
    const cards = grid.querySelectorAll('.horoscope-card');
    cards.forEach(card => {
      const sign = card.dataset.sign;
      const list = data[sign] || [];
      const bodyEl = card.querySelector('.horoscope-text');
      if (!bodyEl) return;
      const current = bodyEl.innerHTML.trim();
      const next = pickDifferent(list, current);
      bodyEl.innerHTML = next;
    });
    btn.classList.add('rolling');
    setTimeout(() => btn.classList.remove('rolling'), 400);
  });
})();
