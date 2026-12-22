// Vorbestell-Formular „Die Tüte für morgen“: Summe, Abholzeiten, Zwischenspeicher, Bestätigung.
const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];
const pad = (n) => String(n).padStart(2, '0');
const fmt = (min) => `${pad(Math.floor(min / 60) % 24)}:${pad(Math.round(min) % 60)}`;

(function order() {
  const form = $('#tuete-form');
  if (!form) return;
  const inputs = $$('.qty input', form);
  const totalEl = $('[data-total]', form);
  const countEl = $('[data-count]', form);
  const consent = $('input[name="privacy"]', form);
  const msg = $('[data-msg]', form);
  const submit = $('[data-submit]', form);
  const done = $('[data-done]');
  const euro = new Intl.NumberFormat('de-DE', { style: 'currency', currency: 'EUR' });

  const count = (input) => Math.max(0, Math.min(20, parseInt(input.value, 10) || 0));

  /* Abholzeiten nur innerhalb der Öffnungszeiten von morgen (Berliner Datum), z. B. sonntags erst ab 7 Uhr */
  const dayEl = $('[data-pickup-day]', form);
  const radios = $$('input[name="pickup"]', form);
  function pickupLimits() {
    if (!dayEl) return;
    const hours = JSON.parse(dayEl.dataset.hours);
    const [y, m, d] = new Intl.DateTimeFormat('en-CA', { timeZone: 'Europe/Berlin' }).format(new Date()).split('-').map(Number);
    const morgen = new Date(Date.UTC(y, m - 1, d + 1, 12));
    const h = hours.find((x) => x.days.includes(morgen.getUTCDay()));
    const label = morgen.toLocaleDateString('de-DE', { weekday: 'long', day: 'numeric', month: 'long', timeZone: 'UTC' });
    dayEl.textContent = h ? `Abholung am ${label}, ${fmt(h.open)} bis ${fmt(h.close)} Uhr geöffnet.` : `Am ${label} ist geschlossen.`;
    radios.forEach((r) => {
      const [hh, mm] = r.value.split(':').map(Number);
      const t = hh * 60 + mm;
      r.disabled = !h || t < h.open || t >= h.close;
    });
    const cur = radios.find((r) => r.checked);
    if (!cur || cur.disabled) { const first = radios.find((r) => !r.disabled); if (first) first.checked = true; }
  }

  function refresh() {
    let cents = 0;
    inputs.forEach((input) => {
      const n = count(input);
      input.value = String(n);
      cents += n * Number(input.dataset.cents);
      input.closest('.order__row').classList.toggle('is-picked', n > 0);
      const row = input.closest('.qty');
      $('[data-step="-1"]', row).disabled = n <= 0;
      $('[data-step="1"]', row).disabled = n >= 20;
    });
    totalEl.textContent = euro.format(cents / 100);
    const pieces = inputs.reduce((sum, i) => sum + count(i), 0);
    if (countEl) countEl.textContent = pieces === 0 ? 'Noch nichts gewählt' : `Ihre Tüte: ${pieces} Artikel`;
    if (cents > 0) msg.textContent = '';
    // Zähler im Film und der Knopf in der Kopfleiste zeigen dieselbe Tüte
    document.dispatchEvent(new CustomEvent('tuete', { detail: { cents, items: Object.fromEntries(inputs.map((i) => [i.name, count(i)])) } }));
    return cents;
  }

  form.addEventListener('click', (e) => {
    const btn = e.target.closest('[data-step]');
    if (!btn) return;
    const input = $('input', btn.closest('.qty'));
    input.value = String(count(input) + Number(btn.dataset.step));
    refresh();
  });
  inputs.forEach((input) => input.addEventListener('input', refresh));

  /* Eingaben nie verlieren: Zwischenspeicher im Tab (sessionStorage), Einwilligung wird nie gespeichert */
  const KEY = 'form:' + location.pathname;
  const fields = () => $$('#f-name, #f-tel', form);
  const save = () => {
    try {
      sessionStorage.setItem(KEY, JSON.stringify({
        q: inputs.map((i) => count(i)),
        pickup: ($('input[name="pickup"]:checked', form) || {}).value || '',
        f: fields().map((f) => f.value),
      }));
    } catch (err) { console.error('[tuete] Zwischenspeicher', err); }
  };
  try {
    const d = JSON.parse(sessionStorage.getItem(KEY) || 'null');
    if (d) {
      inputs.forEach((i, k) => { i.value = String(d.q?.[k] || 0); });
      const r = $$('input[name="pickup"]', form).find((x) => x.value === d.pickup);
      if (r) r.checked = true;
      fields().forEach((f, k) => { f.value = d.f?.[k] || ''; });
    }
  } catch (err) { console.error('[tuete] Zwischenspeicher', err); }
  pickupLimits();
  if (consent) consent.checked = false;
  window.addEventListener('pageshow', () => { if (consent) consent.checked = false; pickupLimits(); });
  form.addEventListener('input', save);
  form.addEventListener('change', save);
  form.addEventListener('click', () => window.setTimeout(save, 0));
  refresh();

  $$('#f-name, #f-tel', form).forEach((f) => f.addEventListener('input', () => f.removeAttribute('aria-invalid')));

  form.addEventListener('submit', (e) => {
    e.preventDefault();
    const cents = refresh();
    const name = $('#f-name', form);
    const tel = $('#f-tel', form);
    const bad = [name, tel].filter((f) => !f.value.trim());
    [name, tel].forEach((f) => (bad.includes(f) ? f.setAttribute('aria-invalid', 'true') : f.removeAttribute('aria-invalid')));

    if (cents === 0) {
      msg.textContent = 'Bitte wählen Sie mindestens einen Artikel.';
      $('.qty button[data-step="1"]', form).focus();
      return;
    }
    if (bad.length) {
      msg.textContent = 'Bitte tragen Sie Name und Telefonnummer ein.';
      bad[0].focus();
      return;
    }
    consent.closest('.consent').classList.toggle('is-invalid', !consent.checked);
    if (!consent.checked) {
      msg.textContent = 'Bitte bestätigen Sie den Hinweis zum Datenschutz.';
      consent.focus();
      return;
    }

    msg.textContent = '';
    submit.setAttribute('aria-busy', 'true');
    submit.disabled = true;
    const label = submit.textContent;
    submit.textContent = 'Wird gesendet …';

    window.setTimeout(() => {
      const pickup = $('input[name="pickup"]:checked', form).value;
      const lines = inputs
        .filter((i) => count(i) > 0)
        .map((i) => `<li><span>${count(i)} × ${i.closest('.order__row').querySelector('.order__name').textContent}</span><span>${euro.format((count(i) * Number(i.dataset.cents)) / 100)}</span></li>`)
        .join('');
      $('[data-done-title]', done).textContent = `Danke, ${name.value.trim()}. Ihre Tüte liegt morgen um ${pickup} Uhr bereit.`;
      $('[data-done-list]', done).innerHTML = `${lines}<li><strong>Summe</strong><strong>${euro.format(cents / 100)}</strong></li>`;
      try { sessionStorage.removeItem(KEY); } catch (err) { console.error('[tuete] Zwischenspeicher', err); }
      form.hidden = true;
      done.hidden = false;
      done.focus({ preventScroll: true });
      done.scrollIntoView({ block: 'nearest' });
      submit.removeAttribute('aria-busy');
      submit.disabled = false;
      submit.textContent = label;
    }, 450);
  });

  $('[data-done-new]', done)?.addEventListener('click', () => {
    form.reset();
    inputs.forEach((i) => { i.value = '0'; });
    [$('#f-name', form), $('#f-tel', form)].forEach((f) => f.removeAttribute('aria-invalid'));
    consent.closest('.consent').classList.remove('is-invalid');
    msg.textContent = '';
    pickupLimits();
    refresh();
    try { sessionStorage.removeItem(KEY); } catch (err) { console.error('[tuete] Zwischenspeicher', err); }
    done.hidden = true;
    form.hidden = false;
    form.scrollIntoView({ block: 'start' });
    $('.qty button[data-step="1"]', form).focus({ preventScroll: true });
  });
})();
