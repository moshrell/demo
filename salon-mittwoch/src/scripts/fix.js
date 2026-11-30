// Salon Mittwoch — правки 23–24.11.2026: плавающие кнопки, «ab» в итоге, интро, карта в два клика
const MOD = '[salon-mittwoch/fix]';
const KEY = 'mittwoch-intro-gesehen';

// 1) Телефон: «Portfolio» и «↑» не закрывают калькулятор и запись; «Portfolio» виден только на первом экране и в подвале
try {
  const watch = (sel, cls, margin) => {
    const els = [...document.querySelectorAll(sel)];
    const vis = new Set();
    const io = new IntersectionObserver((es) => {
      for (const e of es) e.isIntersecting ? vis.add(e.target) : vis.delete(e.target);
      document.body.classList.toggle(cls, vis.size > 0);
    }, { rootMargin: margin });
    els.forEach((el) => io.observe(el));
  };
  watch('#leistungen, #termin', 'fx-floats-off', '0px 0px -10% 0px');
  watch('#salon, #leistungen, #cut, #arbeiten, #team, #stimmen, #termin, #kontakt', 'fx-pill-off', '-45% 0px -45% 0px');
} catch (e) { console.error(MOD, 'Schwebende Knöpfe', e); }

// 2) При консультации итог калькулятора — ориентир: «ab 239 €»
window.addEventListener('mittwoch:selection', (ev) => {
  try {
    const sec = document.getElementById('leistungen');
    const hint = sec.querySelector('.hint-consult');
    const price = sec.querySelector('.t-price');
    if (hint && price && !hint.hidden && ev.detail.items.length) price.textContent = `ab ${ev.detail.total} €`;
  } catch (e) { console.error(MOD, 'Preis', e); }
});

// 3) Интро: кто нажал «Überspringen», при следующем визите сразу попадает на главный экран
const skip = document.getElementById('skip');
const seen = () => {
  try { localStorage.setItem(KEY, String(Date.now())); } catch (e) { console.error(MOD, 'localStorage', e); }
};
skip?.addEventListener('click', () => seen());
let again = false;
try {
  const t = Number(localStorage.getItem(KEY));
  again = t > 0 && Date.now() - t < 1000 * 60 * 60 * 24 * 60;
} catch (e) { console.error(MOD, 'localStorage', e); }
if (again && skip && !location.hash && scrollY < 10 && !new URLSearchParams(location.search).has('intro')) {
  const t0 = performance.now();
  const go = () => {
    if (window.__salon) { skip.click(); return; }
    if (performance.now() - t0 < 6000) requestAnimationFrame(go);
  };
  requestAnimationFrame(go);
}

// 4) Карта: OpenStreetMap грузится только после нажатия (до этого — рисунок, без запросов к третьим лицам)
try {
  const btn = document.querySelector('.fx-map-load');
  btn?.addEventListener('click', () => {
    const fig = btn.closest('.map');
    const f = document.createElement('iframe');
    f.title = 'Karte: Salon Mittwoch, Hannover (OpenStreetMap)';
    f.loading = 'lazy';
    f.referrerPolicy = 'no-referrer';
    f.src = btn.dataset.src;
    fig.querySelector('svg')?.replaceWith(f);
    btn.remove();
  });
} catch (e) { console.error(MOD, 'Karte', e); }
