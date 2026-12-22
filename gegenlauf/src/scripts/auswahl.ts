// Eigene Auswahlliste statt des Systemdialogs. Das <select> bleibt als Datenquelle und für Seiten ohne Skript erhalten.
// Bedienung: Tippen, Pfeiltasten, Pos1/Ende, Enter, Escape. Öffnet an Ort und Stelle, nichts verschiebt sich.
export function auswahl(sel: HTMLSelectElement) {
  const huelle = sel.closest<HTMLElement>('.wahl')!, id = sel.id;
  const knopf = document.createElement('button'), text = document.createElement('span'), liste = document.createElement('ul');
  knopf.type = 'button'; knopf.className = 'wahl__knopf'; knopf.id = `${id}-knopf`; text.id = `${id}-wert`;
  knopf.setAttribute('aria-haspopup', 'listbox'); knopf.setAttribute('aria-expanded', 'false'); knopf.setAttribute('aria-controls', `${id}-liste`);
  knopf.setAttribute('aria-labelledby', `${huelle.dataset.label} ${text.id}`); knopf.append(text);
  liste.className = 'wahl__liste'; liste.id = `${id}-liste`; liste.setAttribute('role', 'listbox'); liste.setAttribute('aria-labelledby', huelle.dataset.label!); liste.tabIndex = -1; liste.hidden = true;
  const punkte = [...sel.options].map((o, i) => {
    const li = document.createElement('li'); li.id = `${id}-o${i}`; li.setAttribute('role', 'option'); li.textContent = o.textContent;
    li.addEventListener('click', () => nimm(i)); li.addEventListener('pointermove', (e) => { if (e.pointerType === 'mouse') zeige(i, false); });
    liste.append(li); return li;
  });
  sel.classList.add('sr'); sel.tabIndex = -1; sel.setAttribute('aria-hidden', 'true'); huelle.append(knopf, liste);
  document.querySelector(`label[for="${id}"]`)?.addEventListener('click', (e) => { e.preventDefault(); knopf.focus(); });

  let an = 0;
  const offen = () => !liste.hidden;
  function zeige(i: number, rollen = true) {
    an = Math.max(0, Math.min(punkte.length - 1, i));
    punkte.forEach((p, k) => p.toggleAttribute('data-an', k === an)); liste.setAttribute('aria-activedescendant', punkte[an].id);
    if (rollen) { const p = punkte[an]; if (p.offsetTop < liste.scrollTop) liste.scrollTop = p.offsetTop; else if (p.offsetTop + p.offsetHeight > liste.scrollTop + liste.clientHeight) liste.scrollTop = p.offsetTop + p.offsetHeight - liste.clientHeight; }
  }
  function auf() {
    const r = knopf.getBoundingClientRect(), unten = innerHeight - r.bottom - 16, hoch = punkte.length * 48 + 10;
    const nachOben = huelle.dataset.nurUnten === undefined && unten < Math.min(hoch, 240) && r.top - 16 > unten;
    liste.hidden = false; liste.toggleAttribute('data-oben', nachOben);
    liste.style.maxHeight = `${Math.round(Math.max(150, Math.min(hoch, nachOben ? r.top - 16 : unten)))}px`;
    knopf.setAttribute('aria-expanded', 'true'); document.documentElement.toggleAttribute('data-auswahl-offen', true);
    zeige(sel.selectedIndex); liste.focus({preventScroll: true});
  }
  function zu(fokus = true) {
    if (!offen()) return;
    liste.hidden = true; knopf.setAttribute('aria-expanded', 'false'); document.documentElement.toggleAttribute('data-auswahl-offen', false);
    if (fokus) knopf.focus({preventScroll: true});
  }
  function nimm(i: number) { zu(); if (sel.selectedIndex !== i) { sel.selectedIndex = i; sel.dispatchEvent(new Event('change', {bubbles: true})); } }
  knopf.addEventListener('click', () => (offen() ? zu() : auf()));
  knopf.addEventListener('keydown', (e) => { if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); auf(); } });
  liste.addEventListener('keydown', (e) => {
    const zug: Record<string, () => void> = {ArrowDown: () => zeige(an + 1), ArrowUp: () => zeige(an - 1), Home: () => zeige(0), End: () => zeige(punkte.length - 1), Enter: () => nimm(an), ' ': () => nimm(an), Escape: () => zu()};
    if (zug[e.key]) { e.preventDefault(); zug[e.key](); } else if (e.key === 'Tab') zu();
  });
  document.addEventListener('pointerdown', (e) => { if (offen() && !huelle.contains(e.target as Node)) zu(false); });
  return () => { text.textContent = sel.selectedOptions[0].textContent; punkte.forEach((p, k) => p.setAttribute('aria-selected', String(k === sel.selectedIndex))); };
}
