// Studio Kamm: данные формы сертификата переживают перезагрузку (sessionStorage), 25.11.2026
const form = document.querySelector('form.gift');
const KEY = `kamm-gift:${location.pathname}`;
if (form) {
  const fields = () => [...form.elements].filter((e) => e.name && e.type !== 'submit' && e.type !== 'checkbox');
  try {
    const saved = JSON.parse(sessionStorage.getItem(KEY) || 'null');
    if (saved) {
      for (const e of fields()) {
        if (!(e.name in saved)) continue;
        if (e.type === 'radio') e.checked = saved[e.name] === e.value;
        else e.value = saved[e.name];
      }
      for (const e of fields()) {
        if (e.type === 'radio' && !e.checked) continue;
        e.dispatchEvent(new Event('input', { bubbles: true }));
        e.dispatchEvent(new Event('change', { bubbles: true }));
      }
    }
  } catch (err) {
    console.error('[kamm-gift] wiederherstellen', err);
  }
  const save = () => {
    const data = {};
    for (const e of fields()) {
      if (e.type === 'radio') { if (e.checked) data[e.name] = e.value; } else data[e.name] = e.value;
    }
    try { sessionStorage.setItem(KEY, JSON.stringify(data)); } catch (err) { console.error('[kamm-gift] speichern', err); }
  };
  form.addEventListener('input', save);
  form.addEventListener('change', save);
  // nach erfolgreichem Absenden (Formular wird ausgeblendet/ersetzt) leeren
  form.addEventListener('submit', () => setTimeout(() => {
    if (!form.isConnected || !form.checkVisibility()) {
      try { sessionStorage.removeItem(KEY); } catch (err) { console.error('[kamm-gift] leeren', err); }
    }
  }, 400));
}
