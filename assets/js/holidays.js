// Holidays page + modal: handles month-tab switching and clickable holiday
// cards that open a <dialog> populated from inlined holidays-data JSON.

(function () {
  // --- helpers (declared first so other functions can reference MONTHS) ---
  const MONTHS = ['January','February','March','April','May','June',
                  'July','August','September','October','November','December'];
  const DAYS_OF_WEEK = ['Sunday','Monday','Tuesday','Wednesday','Thursday','Friday','Saturday'];
  const ORDINALS = ['1st','2nd','3rd','4th','5th'];

  function formatDate(h) {
    if (!h.month) return '';
    const m = MONTHS[Number(h.month) - 1];
    if (h.day) return `${m} ${h.day}`;
    if (h.week && h.day_of_week !== undefined && h.day_of_week !== null) {
      const dow = DAYS_OF_WEEK[Number(h.day_of_week)] || '';
      const ord = ORDINALS[Number(h.week) - 1] || `${h.week}th`;
      return `${ord} ${dow} of ${m}`;
    }
    return m;
  }

  function stripOuterP(s) {
    const m = /^\s*<p>([\s\S]*)<\/p>\s*$/i.exec(s || '');
    return m ? m[1] : (s || '');
  }

  // --- parse inlined holidays JSON ---
  const dataEl = document.getElementById('holidays-data');
  if (!dataEl) return;
  let byId = {};
  try {
    byId = JSON.parse(dataEl.textContent || '{}');
  } catch (e) {
    console.error('Holidays modal: failed to parse holidays-data', e);
  }

  // --- homepage "Upcoming Holidays" list, resolved for the *current* month ---
  // The full dataset ships inlined in the page, so the list stays correct every
  // month with no rebuild — the month is resolved here, in the visitor's
  // browser, at view time (mirroring the horoscopes approach). The HTML baked in
  // by build.py is only a no-JS fallback and gets replaced.
  function buildHolidayCard(h) {
    const card = document.createElement('div');
    card.className = 'holiday' + (h.has_more ? ' has-more' : '');
    if (h.has_more) {
      card.setAttribute('data-holiday-id', h.id);
      card.setAttribute('role', 'button');
      card.setAttribute('tabindex', '0');
    }
    const head = document.createElement('div');
    const titleEl = document.createElement('span');
    titleEl.className = 'holiday-title';
    titleEl.textContent = h.title || '';
    head.appendChild(titleEl);
    if (h.day) {
      const dateEl = document.createElement('span');
      dateEl.className = 'holiday-date';
      dateEl.textContent = MONTHS[Number(h.month) - 1] + ' ' + h.day;
      head.appendChild(dateEl);
    }
    card.appendChild(head);
    const desc = stripOuterP(h.description);
    if (desc) {
      const p = document.createElement('p');
      p.innerHTML = desc;
      card.appendChild(p);
    }
    return card;
  }

  const listEl = document.getElementById('holidays-list');
  if (listEl) {
    const month = (new Date()).getMonth() + 1; // 1..12
    const items = Object.keys(byId)
      .map(k => byId[k])
      .filter(h => Number(h.month) === month)
      .sort((a, b) => (a.day || 0) - (b.day || 0) || (a.id || 0) - (b.id || 0));

    listEl.textContent = '';
    if (items.length) {
      items.forEach(h => listEl.appendChild(buildHolidayCard(h)));
    } else {
      const empty = document.createElement('p');
      empty.className = 'empty';
      empty.textContent = 'No holidays this month.';
      listEl.appendChild(empty);
    }

    const heading = document.querySelector('#upcoming-holidays h1');
    if (heading) heading.textContent = 'Upcoming Holidays — ' + MONTHS[month - 1];
  }

  // --- modal wiring ---
  const modal = document.getElementById('holiday-modal');
  if (modal) {
    const titleEl = document.getElementById('modal-title');
    const ruEl    = document.getElementById('modal-russian-title');
    const dateEl  = document.getElementById('modal-date');
    const bodyEl  = document.getElementById('modal-body');
    const figEl   = document.getElementById('modal-figure');
    const imgEl   = document.getElementById('modal-image');

    function openFor(id) {
      const h = byId[id];
      if (!h || !h.has_more) return;
      titleEl.textContent = h.title || '';
      ruEl.textContent = h.russian_title || '';
      ruEl.hidden = !(h.russian_title && h.russian_title.trim());
      dateEl.textContent = formatDate(h);
      if (figEl && imgEl) {
        if (h.image) {
          imgEl.src = h.image;
          imgEl.alt = h.title || '';
          figEl.hidden = false;
        } else {
          imgEl.removeAttribute('src');
          figEl.hidden = true;
        }
      }
      bodyEl.innerHTML = h.long_description || h.description || '';
      if (typeof modal.showModal === 'function') {
        modal.showModal();
      } else {
        modal.setAttribute('open', '');
      }
    }

    document.addEventListener('click', (e) => {
      const card = e.target.closest('.holiday[data-holiday-id]');
      if (!card) return;
      const id = card.dataset.holidayId;
      if (!byId[id] || !byId[id].has_more) return;
      e.preventDefault();
      openFor(id);
    });

    // Keyboard activation for the role="button" cards
    document.addEventListener('keydown', (e) => {
      if (e.key !== 'Enter' && e.key !== ' ') return;
      const card = e.target.closest('.holiday[data-holiday-id]');
      if (!card) return;
      e.preventDefault();
      const id = card.dataset.holidayId;
      if (byId[id] && byId[id].has_more) openFor(id);
    });

    // Click on the backdrop closes the dialog
    modal.addEventListener('click', (e) => {
      if (e.target === modal) modal.close();
    });
  }

  // --- month tab switching (only on /holidays/) ---
  const tabs = document.querySelectorAll('.month-tab');
  const panels = document.querySelectorAll('.month-panel');
  if (tabs.length && panels.length) {
    function selectMonth(m) {
      tabs.forEach(t => t.classList.toggle('current', Number(t.dataset.month) === m));
      panels.forEach(p => { p.hidden = (Number(p.dataset.month) !== m); });
      const slug = MONTHS[m - 1].toLowerCase();
      if (location.hash !== '#' + slug) {
        history.replaceState(null, '', '#' + slug);
      }
    }
    tabs.forEach(t => {
      t.addEventListener('click', (e) => {
        e.preventDefault();
        selectMonth(Number(t.dataset.month));
      });
    });
    let initial = (new Date()).getMonth() + 1;
    const hashSlug = location.hash.slice(1).toLowerCase();
    const fromHash = MONTHS.findIndex(m => m.toLowerCase() === hashSlug);
    if (fromHash >= 0) initial = fromHash + 1;
    selectMonth(initial);
  }
})();
