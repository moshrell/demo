// Oberfläche: Auswahl → Preis → Szene → Anfrage. Alles, was eingegeben wird, bleibt in diesem Tab erhalten.
import { START, rechne, zeilen, euro, preisText, dauerText, type Plan } from './rechner';
import type { ArbeitId, Meldung, Wahl } from './szene';
import { RUHE, texte } from './texte';
import type { P2 } from './boden';

const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T, alle = <T extends HTMLElement>(s: string) => [...document.querySelectorAll<T>(s)];
const form = $<HTMLFormElement>('planer'), base = document.body.dataset.base!, KEY = 'tiefgang:plan';
const wert = (n: string) => (form.elements.namedItem(n) as HTMLInputElement | RadioNodeList | null), liste = (n: string) => alle<HTMLInputElement>(`#planer input[name="${n}"]:checked`).map((i) => i.value), feld = (n: string) => wert(n) as HTMLInputElement;
let weg: P2[] | null = null;
/** nichts ist vorausgewählt: erst wer wählt, sieht Ablauf und Preis */
const gewaehlt = () => (liste('arbeit')[0] ?? null) as Plan['arbeit'] | null;

const lies = (): Plan => ({
  arbeit: (liste('arbeit')[0] ?? START.arbeit) as Plan['arbeit'], zugang: (liste('zugang')[0] ?? 'offen') as Plan['zugang'],
  h: { laenge: +feld('h-laenge').value, unklar: feld('h-unklar').checked, leitungen: liste('leitungen') as never, flaeche: liste('flaeche') as never },
  e: { breite: +feld('e-breite').value, laenge: +feld('e-laenge').value, stein: liste('stein')[0] as never },
  k: { laenge: +feld('k-laenge').value, unklar: feld('k-unklar').checked, daemmung: liste('daemmung')[0] !== 'nein' },
  b: { flaeche: +feld('b-flaeche').value, keller: liste('keller')[0] as never, platte: liste('platte')[0] !== 'nein' },
});
const zahl = (n: number, k = 0) => n.toLocaleString('de-DE', { minimumFractionDigits: k, maximumFractionDigits: 2 });
const reihe = (k: string, v: string, summe = false) => { const d = document.createElement('div'), a = document.createElement('dt'), b = document.createElement('dd'); a.textContent = k; b.textContent = v; if (summe) d.dataset.summe = ''; d.append(a, b); return d; };
const FOLGE = { schmal: 'Dann ersetzt Handarbeit oder ein Saugbagger an der Straße den Bagger im Modell. Preis und Dauer rechnen das schon mit.', mittel: 'Dann passt der Minibagger, ab 1,80 m auch der Kompaktbagger. Schotter und Erde fährt ein kleiner Raupendumper.', breit: 'Dann kommen auch der große Bagger und der Kipper direkt an die Baustelle.', offen: 'Kein Problem, das messen wir bei der Besichtigung.' };

function anzeigen() {
  const da = gewaehlt(); $('rechner').hidden = $('ab').hidden = !da; for (const s of alle('.of__total')) s.hidden = !da; for (const l of alle('[data-wahl]')) l.hidden = (l.dataset.wahl === 'ja') !== !!da;
  if (!da) { $('plan-zeilen').replaceChildren(reihe('Arbeit', 'noch nicht gewählt')); for (const d of alle('[data-mehr]')) d.hidden = false; return; }
  const p = lies(), e = rechne(p), preis = preisText(e);
  for (const id of ['summe', 'ab']) $(id).textContent = preis;
  $('dauer').textContent = dauerText(e); for (const id of ['summe', 'ab']) $(id).classList.toggle('lang', e.offen); $('posten').hidden = e.offen;
  $('posten').replaceChildren(...e.posten.map((x) => reihe(x.name, euro(x.euro))));
  $('annahme').hidden = !e.annahme; $('annahme').textContent = e.annahme ?? '';
  $('plan-zeilen').replaceChildren(...zeilen(p).map(([k, v]) => reihe(k, v, k === 'Preis')));
  document.querySelector('[data-preis]')!.textContent = preis; document.querySelector('[data-arbeit]')!.textContent = zeilen(p)[0][1];
  for (const d of alle('[data-fuer]')) d.hidden = d.dataset.fuer !== p.arbeit; for (const d of alle('[data-mehr]')) d.hidden = d.dataset.mehr === p.arbeit; for (const d of alle('[data-drin]')) d.hidden = d.dataset.drin !== p.arbeit;
  const aus: Record<string, string> = { 'h-laenge': `${p.h.laenge} m`, 'e-breite': `${zahl(p.e.breite)} m`, 'e-laenge': `${p.e.laenge} m`, 'k-laenge': `${p.k.laenge} m`, 'b-flaeche': `${p.b.flaeche} m²` };
  for (const o of alle('[data-aus]')) o.textContent = aus[o.dataset.aus!];
  for (const r of alle<HTMLInputElement>('input[type=range]')) r.style.setProperty('--p', `${((+r.value - +r.min) / (+r.max - +r.min)) * 100}%`);
  for (const n of ['h', 'k']) feld(`${n}-unklar`).closest('.regler')!.classList.toggle('unklar', feld(`${n}-unklar`).checked);
  $('folge').textContent = e.offen ? 'So kommt kein Bagger ans Baufeld. Ob eine Baustraße oder ein Kran hilft, sehen wir vor Ort. Vorher nennen wir keinen Preis.' : FOLGE[p.zugang]; for (const l of alle('[data-wenn]')) l.hidden = l.dataset.wenn === 'platte' ? !p.b.platte : !p.k.daemmung; $('malen-weg').hidden = !weg;
}
const merken = () => { try { const d: Record<string, unknown> = {}; for (const i of form.querySelectorAll<HTMLInputElement>('input')) { if (i.type === 'range') d[i.name] = i.value; else if (i.type === 'checkbox') d[i.name] = [...((d[i.name] as string[]) ?? []), ...(i.checked ? [i.value] : [])]; else if (i.checked) d[i.name] = i.value; } sessionStorage.setItem(KEY, JSON.stringify({ d, weg })); } catch (e) { console.error('[planer] merken', e); } };
// Neu laden heißt: von vorn ansehen. Dann ist keine Arbeit gewählt und die Seite beginnt oben; Maße, Antworten und Kontaktdaten bleiben. Zurück aus Datenschutz oder Impressum bleibt alles, wie es war.
const neuGeladen = (performance.getEntriesByType('navigation')[0] as PerformanceNavigationTiming | undefined)?.type === 'reload'; if (neuGeladen) { history.scrollRestoration = 'manual'; scrollTo(0, 0); }
try { const r = sessionStorage.getItem(KEY); if (r) { const { d, weg: g } = JSON.parse(r); for (const i of form.querySelectorAll<HTMLInputElement>('input')) if (i.name in d) { if (i.type === 'range') i.value = d[i.name]; else if (i.type === 'checkbox') i.checked = d[i.name].includes(i.value); else i.checked = d[i.name] === i.value && !(neuGeladen && i.name === 'arbeit'); } weg = Array.isArray(g) ? g : null; } } catch (e) { console.error('[planer] lesen', e); }

// ── Szene ──
type Api = Awaited<ReturnType<(typeof import('./szene'))['starte']>>; let api: Api | null = null;
const wahl = (): Wahl => { const p = lies(); return { leitungen: p.h.leitungen, weg, stein: p.e.stein, daemmung: p.k.daemmung, keller: p.b.keller === 'ja', platte: p.b.platte }; };
const melden = (m: Meldung) => {
  const t = $('takte'); if (m.arbeit === 'ruhe') { t.replaceChildren(); $('schritt').textContent = RUHE.titel; was(RUHE.text); return; }
  if (t.childElementCount !== m.titel.length) t.replaceChildren(...m.titel.map((_, i) => { const b = document.createElement('button'); b.type = 'button'; b.append(document.createElement('i')); b.addEventListener('click', () => (api ? api.schritt(i) : vorab(i))); return b; }));
  [...t.children].forEach((b, i) => { b.className = i < m.schritt || m.fertig ? 'war' : i === m.schritt ? 'ist' : ''; b.setAttribute('aria-label', `Schritt ${i + 1}: ${m.titel[i]}`); if (i !== m.schritt || m.fertig) (b.firstElementChild as HTMLElement).style.removeProperty('--f'); if (i === m.schritt) b.setAttribute('aria-current', 'step'); else b.removeAttribute('aria-current'); });
  $('schritt').textContent = `${m.schritt + 1}. ${m.titel[m.schritt]}`; was(m.text);
};
const fort = (u: number) => { const i = document.querySelector<HTMLElement>('#takte .ist i'), v = `${Math.round(u * 100)}%`; if (i && i.style.getPropertyValue('--f') !== v) i.style.setProperty('--f', v); };
/** Antwort ist angekommen, aber noch nicht dran: kurz sagen, wo man sie sieht, dann steht wieder der Text zum Schritt da */
let notizBis = 0, wasText = '';
const notiz = (s: string) => { clearTimeout(notizBis); $('was').textContent = s; $('was').classList.add('notiz'); notizBis = window.setTimeout(() => { notizBis = 0; $('was').classList.remove('notiz'); $('was').textContent = wasText; }, 4200); };
const was = (s: string) => { wasText = s; if (!notizBis) $('was').textContent = s; };
const gemerkt = (name: string, r: { schritt: number; titel: string }) => { const p = lies(); notiz(name === 'platte' && !p.b.platte ? 'Notiert: ohne Bodenplatte. Die Arbeit endet dann mit der Tragschicht.' : `Notiert. Zu sehen in Schritt ${r.schritt + 1}: ${r.titel}.`); };
/** Schritte und Text ohne Modell: steht sofort da, auch wenn 3D noch lädt oder fehlt */
const vorab = (i = 0) => { const a = gewaehlt(); if (!a) return; const t = texte(a, wahl()); melden({ arbeit: a, titel: t.map((x) => x.titel), schritt: i, text: t[i].text, fertig: false, anteil: 0 }); };
/** Antworten, die das Modell sofort zeigt, ohne die Arbeit von vorn zu beginnen */
const IM_MODELL = ['leitungen', 'stein', 'daemmung', 'keller', 'platte'];
let warte = 0, aktiv = '';
// Noch einmal auf die gewählte Arbeit tippen: von vorn ansehen
form.addEventListener('click', (e) => { const i = e.target as HTMLInputElement; if (i.name !== 'arbeit' || i.type !== 'radio') return; if (i.value === aktiv && i.checked) { malen(false); api?.zeige(lies().arbeit, wahl(), 0); } aktiv = i.value; });
form.addEventListener('input', (e) => {
  const i = e.target as HTMLInputElement;
  if ((i.name === 'leitungen' || i.name === 'flaeche') && !liste(i.name).length) i.checked = true; // mindestens eine Antwort
  anzeigen(); merken(); document.dispatchEvent(new Event('plan-neu'));
  if (i.name === 'arbeit') { malen(false); clearTimeout(warte); if (api) api.zeige(lies().arbeit, wahl(), 0); else vorab(); }
  else if (IM_MODELL.includes(i.name)) { if (!$('malen').hidden) { malen(false); api?.zurueck(); } clearTimeout(warte); warte = window.setTimeout(() => { if (!api) return vorab(); const r = api.aendern(wahl()); if (r) gemerkt(i.name, r); }, i.type === 'checkbox' ? 450 : 60); }
});
form.addEventListener('submit', (e) => e.preventDefault());

const malen = (an: boolean) => { $('malen').hidden = !an; $('dreh').hidden = an; $('malen-an').setAttribute('aria-pressed', String(an)); api?.zeichnen(an); if (an) { $('schritt').textContent = 'Wo soll die Leitung liegen?'; was('Mit dem Finger über den Rasen ziehen, der Bagger gräbt genau dort.'); } };
$('malen-an').addEventListener('click', () => malen(true));
$('malen-ab').addEventListener('click', () => { malen(false); api?.zurueck(); });
$('malen-weg').addEventListener('click', () => { weg = null; anzeigen(); merken(); api?.zeige('hausanschluss', wahl(), 1); });
const gezeichnet = (p: P2[] | null) => { if (!p) { was('Das war zu kurz: bitte vom Haus bis zur Straße ziehen.'); return; } weg = p; anzeigen(); merken(); malen(false); api?.zeige('hausanschluss', wahl(), 1); };

const softwareGL = () => { // Messroboter und Geräte ohne Grafikchip bekommen Standbilder statt Dauer-3D
  const gl = document.createElement('canvas').getContext('webgl2'); if (!gl) return null;
  const i = gl.getExtension('WEBGL_debug_renderer_info'), n = i ? String(gl.getParameter(i.UNMASKED_RENDERER_WEBGL)) : ''; gl.getExtension('WEBGL_lose_context')?.loseContext(); return /swiftshader|llvmpipe|softpipe|software|basic render/i.test(n);
};
try { if (sessionStorage.getItem('tiefgang:gedreht')) $('dreh').classList.add('weg'); } catch { /* nur Komfort */ }
async function los() {
  const q = new URLSearchParams(location.search), software = q.has('halt') || q.has('echt') ? false : softwareGL(); if (software === null) return; // das Standbild bleibt stehen
  const { starte } = await import('./szene');
  const a = await starte($<HTMLCanvasElement>('grube'), base, { software, ruhig: matchMedia('(prefers-reduced-motion: reduce)').matches, melden, hinweis: $('schild'), gezeichnet, fort, gedreht: () => { $('dreh').classList.add('weg'); try { sessionStorage.setItem('tiefgang:gedreht', '1'); } catch { /* nur Komfort */ } } });
  if (q.has('halt')) a.test.halt();
  const id: ArbeitId = gewaehlt() ?? 'ruhe'; a.zeige(id, wahl(), 0);
  await a.bereit(); document.querySelector('.bild')!.classList.add('da'); (window as unknown as { __grube: unknown }).__grube = a; a.groesse(); api = a;
  if ((gewaehlt() ?? 'ruhe') !== id) a.zeige(gewaehlt() ?? 'ruhe', wahl(), 0);
}
anzeigen(); vorab(); aktiv = gewaehlt() ?? ''; requestAnimationFrame(() => setTimeout(() => los().catch((e) => console.error('[szene]', e)), 30));

// ── Passt der Bagger durch? ──
{
  const r = $<HTMLInputElement>('tor'), punkte = alle('#torliste li'), bilder = alle<HTMLImageElement>('#torbild img');
  const stelle = () => {
    const b = +r.value; $('tor-aus').textContent = `${b.toLocaleString('de-DE', { minimumFractionDigits: 2 })} m`; $('torbild').style.setProperty('--tor', String(b)); r.style.setProperty('--p', `${((b - 0.5) / 2.5) * 100}%`);
    let best = -1; punkte.forEach((li, i) => { const ok = +li.dataset.breite! + 0.04 <= b; li.classList.toggle('nein', !ok); if (ok) best = i; }); bilder.forEach((im, i) => im.classList.toggle('da', i === best));
    const t = $('tor-text'); if (best < 0) { t.textContent = 'Hier kommt keine Maschine durch. Wir graben von Hand oder saugen die Erde von der Straße aus ab.'; return; } const s = document.createElement('b'); s.textContent = punkte[best].dataset.name!; t.replaceChildren(s, ` passt: ${punkte[best].dataset.wofuer}.`);
  };
  r.addEventListener('input', stelle); stelle();
}
