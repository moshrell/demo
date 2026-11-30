// Salon Nelke — правки 23.11.2026: плашка «Portfolio», кнопка «Anrufen», галерея работ
const pill = document.querySelector('.demo-pill');
const fab = document.querySelector('.call-fab');
const foot = document.querySelector('.footer');
const busy = ['#karte', '#termin', '#kontakt'].map((s) => document.querySelector(s)).filter(Boolean);
const seen = new Set();
let footIn = false;

try {
  const io = new IntersectionObserver((list) => {
    for (const e of list) {
      if (e.target === foot) footIn = e.isIntersecting;
      else e.isIntersecting ? seen.add(e.target) : seen.delete(e.target);
    }
    paint();
  }, { rootMargin: '0px 0px -10% 0px' });
  if (foot) io.observe(foot);
  busy.forEach((s) => io.observe(s));
} catch (err) {
  console.error('[nelke-extra] observer', err);
}

let lastY = scrollY;
let up = false;
let tick = false;
function paint() {
  const y = scrollY;
  const top = y < 300;
  pill?.classList.toggle('away', !(top || footIn || up));
  fab?.classList.toggle('away', top || footIn || seen.size > 0);
}
addEventListener('scroll', () => {
  if (tick) return;
  tick = true;
  requestAnimationFrame(() => {
    const y = scrollY;
    if (y < lastY - 6) up = true;
    else if (y > lastY + 6) up = false;
    lastY = y;
    paint();
    tick = false;
  });
}, { passive: true });
paint();

// Галерея: секция видна, только если загрузилось хотя бы 3 фото
const gal = document.getElementById('arbeiten');
// включается атрибутом data-on у секции, когда фото лежат в img/ (иначе — ни одного запроса)
if (gal && gal.hasAttribute('data-on')) {
  const items = [...gal.querySelectorAll('li[data-src]')];
  let ok = 0;
  let done = 0;
  const finish = () => {
    if (++done < items.length) return;
    if (ok >= 3) gal.hidden = false;
  };
  items.forEach((li) => {
    const probe = new Image();
    probe.onload = () => {
      const img = li.querySelector('img');
      img.src = li.dataset.src;
      ok++;
      finish();
    };
    probe.onerror = () => {
      li.classList.add('miss');
      finish();
    };
    probe.src = li.dataset.src;
  });
}
