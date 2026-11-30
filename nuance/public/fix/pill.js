// Плашка «Portfolio»: прячется при прокрутке вниз, возвращается при прокрутке вверх и у конца страницы
(() => {
  const pill = document.querySelector('.demo-pill');
  if (!pill) return;
  let lastY = scrollY;
  let ticking = false;
  const update = () => {
    ticking = false;
    try {
      const y = scrollY;
      const nearEnd = innerHeight + y >= document.documentElement.scrollHeight - 160;
      if (Math.abs(y - lastY) < 6 && !nearEnd) return;
      pill.classList.toggle('is-hidden', y > lastY && y > 120 && !nearEnd);
      lastY = y;
    } catch (e) { console.error('[demo-pill]', e); }
  };
  addEventListener('scroll', () => { if (!ticking) { ticking = true; requestAnimationFrame(update); } }, { passive: true });
})();
