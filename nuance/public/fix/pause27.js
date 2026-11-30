// Кнопка паузы для фонового ролика с каплями (WCAG 2.2.2: бесконечное движение рядом с текстом можно остановить)
(() => {
  const v = document.querySelector('.bg video');
  const b = document.querySelector('.bg-pause');
  if (!v || !b) return;
  const set = (paused) => {
    b.setAttribute('aria-pressed', String(paused));
    b.setAttribute('aria-label', paused ? 'Hintergrund-Animation fortsetzen' : 'Hintergrund-Animation anhalten');
  };
  b.addEventListener('click', () => {
    try {
      if (v.paused) { const p = v.play(); if (p && p.catch) p.catch((e) => console.error('[nuance-pause]', e)); set(false); }
      else { v.pause(); set(true); }
    } catch (e) { console.error('[nuance-pause]', e); }
  });
  set(false);
})();
