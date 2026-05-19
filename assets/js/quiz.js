// Big Russian Soul quiz — client-side scoring.
//
// The questions and answers are pre-rendered into the form at build time
// (see build.py). On submit we just collect the chosen answer-ids, look up
// their troikas values, average over the question count, and bounce to
// result.html with the score in the URL hash.

(function () {
  const form = document.getElementById('brs-quiz');
  if (!form) return;

  // Pulled from an inline JSON block injected by build.py so we don't need
  // to fetch() — works on file:// as well as served.
  const answersEl = document.getElementById('answers-data');
  const answers = answersEl ? JSON.parse(answersEl.textContent) : null;
  if (!answers) {
    console.warn('No #answers-data block found — quiz scoring will be inert.');
    return;
  }
  const troikasById = Object.fromEntries(
    answers.map(a => [String(a.id), Number(a.troikas) || 0])
  );

  form.addEventListener('submit', (e) => {
    e.preventDefault();

    // Find every question fieldset and confirm it has a checked answer.
    const fieldsets = form.querySelectorAll('fieldset.quiz-q');
    const unanswered = [];
    const picks = [];
    fieldsets.forEach(fs => {
      const checked = fs.querySelector('input[type="radio"]:checked');
      if (!checked) {
        unanswered.push(fs);
        return;
      }
      picks.push(troikasById[checked.value] || 0);
    });

    if (unanswered.length > 0) {
      // Mark each unanswered fieldset and jump to the first
      form.querySelectorAll('fieldset.quiz-q.is-missing').forEach(el => el.classList.remove('is-missing'));
      unanswered.forEach(fs => fs.classList.add('is-missing'));
      const first = unanswered[0];
      first.scrollIntoView({ behavior: 'smooth', block: 'center' });
      const status = document.getElementById('quiz-status') || (() => {
        const el = document.createElement('p');
        el.id = 'quiz-status';
        el.className = 'quiz-status';
        form.querySelector('.quiz-actions').prepend(el);
        return el;
      })();
      status.textContent =
        unanswered.length === 1
          ? 'One question is unanswered. We will not divine your soul from an incomplete record.'
          : `${unanswered.length} questions are unanswered. We will not divine your soul from an incomplete record.`;
      return;
    }

    const total = picks.reduce((s, t) => s + t, 0);
    const stars = Math.max(0, Math.floor(total / picks.length));   // mirror Rails integer-div, clamp to ≥0
    const russian = form.elements.russian.value === '1' ? 1 : 0;

    location.href = 'result.html#stars=' + encodeURIComponent(stars) +
                    '&russian=' + russian;
  });

  // Clear the "is-missing" highlight as soon as the user answers it.
  form.addEventListener('change', (e) => {
    const fs = e.target.closest('fieldset.quiz-q.is-missing');
    if (fs) fs.classList.remove('is-missing');
  });
})();
