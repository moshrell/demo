// Tomás Ferreira: «Pastéis fürs Büro» (24.11.2026).
// Mengen, Vorschläge, Summe mit Lieferung, Tag/Uhrzeit, Kontakt. Eingaben bleiben beim Wechsel auf
// Impressum/Datenschutz erhalten (sessionStorage). Demo: es wird nichts verschickt.
(() => {
  const form = document.getElementById('bo')
  if (!form) return
  const KEY = 'ferreira-buero'
  const MIN = 30 // Mindestbestellwert, €
  const LIEFER = 6 // Lieferung Innenstadt, €
  const FREI_AB = 80 // Lieferung kostenlos ab, €
  const PRESETS = {
    meeting: { nata: 6, bacalhau: 6, bolo: 0, tosta: 0, kaffee: 1 },
    team: { nata: 12, bacalhau: 0, bolo: 6, tosta: 6, kaffee: 2 },
    feier: { nata: 30, bacalhau: 20, bolo: 10, tosta: 0, kaffee: 3 },
  }
  const T = {
    de: {
      leer: 'Noch nichts im Korb', stueck: (n) => `${n} Stück`, krug: (n) => `${n} ${n === 1 ? 'Krug' : 'Krüge'} Kaffee`,
      liefer: (p) => `inkl. Lieferung ${p}`, frei: 'Lieferung kostenlos', fehlt: (p) => `Noch ${p} bis zum Mindestwert`,
      e_leer: 'Bitte wählen Sie zuerst etwas aus.', e_min: (p) => `Mindestbestellwert: ${p}.`,
      e_felder: 'Bitte füllen Sie die markierten Felder aus.', e_ds: 'Bitte bestätigen Sie den Datenschutz-Hinweis.',
      ok_h: (n) => `Danke, ${n}!`, ok_p: (tag, zeit, weg) => `Ihre Anfrage für ${tag}, ${zeit} Uhr (${weg}) ist bei Tomás angekommen. Er bestätigt sie kurz per Telefon oder Nachricht.`,
      abholen: 'Abholung im Café', liefern: 'Lieferung', summe: 'Summe', demo: 'Demo-Seite: Es wurde nichts verschickt.', neu: 'Neue Bestellung',
      tage: ['So', 'Mo', 'Di', 'Mi', 'Do', 'Fr', 'Sa'],
    },
    pt: {
      leer: 'O cesto ainda está vazio', stueck: (n) => `${n} unidades`, krug: (n) => `${n} ${n === 1 ? 'termo' : 'termos'} de café`,
      liefer: (p) => `com entrega ${p}`, frei: 'Entrega grátis', fehlt: (p) => `Faltam ${p} para o mínimo`,
      e_leer: 'Escolhe primeiro alguma coisa.', e_min: (p) => `Encomenda mínima: ${p}.`,
      e_felder: 'Preenche os campos assinalados.', e_ds: 'Confirma a nota de privacidade.',
      ok_h: (n) => `Obrigado, ${n}!`, ok_p: (tag, zeit, weg) => `O teu pedido para ${tag}, às ${zeit} (${weg}) chegou ao Tomás. Ele confirma por telefone ou mensagem.`,
      abholen: 'levantar no café', liefern: 'entrega', summe: 'Total', demo: 'Página de demonstração: nada foi enviado.', neu: 'Nova encomenda',
      tage: ['dom', 'seg', 'ter', 'qua', 'qui', 'sex', 'sáb'],
    },
  }
  const L = () => (document.documentElement.lang === 'pt' ? T.pt : T.de)
  const eur = (n) => n.toLocaleString('de-DE', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + ' €'
  const $ = (s, r = document) => r.querySelector(s)
  const $$ = (s, r = document) => [...r.querySelectorAll(s)]
  const items = $$('.bo__item', form)
  const tag = $('#bo-tag'), zeit = $('#bo-zeit')
  const addr = $('#bo-addr')
  let weg = 'abholen'

  // Uhrzeiten 07:30 bis 16:00, Tag frühestens morgen
  for (let m = 7 * 60 + 30; m <= 16 * 60; m += 30) {
    const v = `${String(Math.floor(m / 60)).padStart(2, '0')}:${String(m % 60).padStart(2, '0')}`
    zeit.append(new Option(v, v, false, v === '09:00'))
  }
  const iso = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
  const morgen = new Date(); morgen.setDate(morgen.getDate() + 1)
  const bis = new Date(); bis.setDate(bis.getDate() + 60)
  tag.min = iso(morgen); tag.max = iso(bis)

  const menge = (li) => Math.max(0, Math.min(+li.querySelector('.bo__qty').max, Math.floor(+li.querySelector('.bo__qty').value || 0)))
  const zwischen = () => items.reduce((s, li) => s + menge(li) * +li.dataset.price, 0)
  const lieferKosten = (z) => (weg === 'liefern' && z > 0 && z < FREI_AB ? LIEFER : 0)

  function render() {
    const t = L()
    let stueck = 0, krug = 0
    items.forEach((li) => {
      const n = menge(li)
      li.classList.toggle('is-on', n > 0)
      if (li.dataset.id === 'kaffee') krug += n; else stueck += n
    })
    const z = zwischen(), l = lieferKosten(z), sum = z + l
    $('#bo-total').textContent = eur(sum)
    const teile = []
    if (stueck) teile.push(t.stueck(stueck))
    if (krug) teile.push(t.krug(krug))
    if (weg === 'liefern' && z > 0) teile.push(l ? t.liefer(eur(l)) : t.frei)
    if (z > 0 && z < MIN) teile.push(t.fehlt(eur(MIN - z)))
    $('#bo-sub').textContent = teile.length ? teile.join(' · ') : t.leer
    addr.hidden = weg !== 'liefern'
    addr.querySelector('input').required = weg === 'liefern'
  }

  // Speichern / Wiederherstellen (Wechsel auf Datenschutz darf nichts löschen)
  function speichern() {
    try {
      const d = { weg, menge: Object.fromEntries(items.map((li) => [li.dataset.id, menge(li)])), felder: {} }
      $$('input[name], select[name], textarea[name]', form).forEach((el) => { d.felder[el.name] = el.type === 'checkbox' ? el.checked : el.value })
      sessionStorage.setItem(KEY, JSON.stringify(d))
    } catch (error) { console.error('[buero] speichern', error) }
  }
  function laden() {
    try {
      const d = JSON.parse(sessionStorage.getItem(KEY) || 'null')
      if (!d) return
      items.forEach((li) => { li.querySelector('.bo__qty').value = d.menge?.[li.dataset.id] ?? 0 })
      Object.entries(d.felder || {}).forEach(([k, v]) => {
        const el = form.elements.namedItem(k)
        if (!el) return
        if (el.type === 'checkbox') el.checked = !!v; else el.value = v
      })
      setWeg(d.weg || 'abholen', false)
    } catch (error) { console.error('[buero] laden', error) }
  }
  function setWeg(w, save = true) {
    weg = w
    $$('[data-weg]', form).forEach((b) => { const on = b.dataset.weg === w; b.setAttribute('aria-checked', String(on)); b.setAttribute('aria-pressed', String(on)) })
    render(); if (save) speichern()
  }

  form.addEventListener('click', (e) => {
    const step = e.target.closest('.bo__btn')
    if (step) {
      const inp = step.parentElement.querySelector('.bo__qty')
      inp.value = Math.max(0, Math.min(+inp.max, (+inp.value || 0) + +step.dataset.d))
      $$('[data-preset]', form).forEach((b) => b.setAttribute('aria-pressed', 'false'))
      render(); speichern(); return
    }
    const pre = e.target.closest('[data-preset]')
    if (pre) {
      const p = PRESETS[pre.dataset.preset]
      items.forEach((li) => { li.querySelector('.bo__qty').value = p[li.dataset.id] ?? 0 })
      $$('[data-preset]', form).forEach((b) => b.setAttribute('aria-pressed', String(b === pre)))
      render(); speichern(); return
    }
    const w = e.target.closest('[data-weg]')
    if (w) setWeg(w.dataset.weg)
  })
  form.addEventListener('input', (e) => {
    if (e.target.matches('.bo__qty')) render()
    if (e.target.getAttribute('aria-invalid') === 'true') e.target.removeAttribute('aria-invalid')
    speichern()
  })
  form.addEventListener('change', speichern)

  form.addEventListener('submit', (e) => {
    e.preventDefault()
    const t = L(), err = $('#bo-err')
    const z = zwischen()
    const fehler = []
    $$('[aria-invalid]', form).forEach((el) => el.removeAttribute('aria-invalid'))
    if (z === 0) fehler.push(t.e_leer)
    else if (z < MIN) fehler.push(t.e_min(eur(MIN)))
    const pflicht = $$('input[required], select[required]', form).filter((el) => el.type !== 'checkbox' && !el.closest('[hidden]'))
    const leer = pflicht.filter((el) => !el.value.trim() || (el === tag && (el.value < tag.min || el.value > tag.max)))
    leer.forEach((el) => el.setAttribute('aria-invalid', 'true'))
    if (leer.length) fehler.push(t.e_felder)
    const ds = form.elements.namedItem('ds')
    if (!ds.checked) { fehler.push(t.e_ds); ds.setAttribute('aria-invalid', 'true') }
    if (fehler.length) {
      err.textContent = fehler.join(' ')
      err.hidden = false
      ;(leer[0] || (z < MIN ? items[0].querySelector('.bo__qty') : ds)).focus({ preventScroll: false })
      return
    }
    err.hidden = true
    const d = new Date(tag.value + 'T12:00:00')
    const tagText = `${t.tage[d.getDay()]}, ${d.toLocaleDateString('de-DE', { day: '2-digit', month: '2-digit' })}`
    const liste = items.filter((li) => menge(li) > 0).map((li) => `<li>${menge(li)} × ${li.querySelector('.bo__name').textContent}</li>`).join('')
    const l = lieferKosten(z)
    const name = form.elements.namedItem('name').value.trim().split(/\s+/)[0]
    const ok = $('#bo-ok')
    ok.innerHTML = ''
    const h = document.createElement('h3'); h.textContent = t.ok_h(name)
    const p = document.createElement('p'); p.textContent = t.ok_p(tagText, zeit.value, weg === 'liefern' ? t.liefern : t.abholen)
    const ul = document.createElement('ul'); ul.innerHTML = liste
    const s = document.createElement('p'); s.innerHTML = `<strong></strong>`; s.firstChild.textContent = `${t.summe}: ${eur(z + l)}`
    const demo = document.createElement('p'); demo.textContent = t.demo
    const neu = document.createElement('button'); neu.type = 'button'; neu.className = 'btn btn--ghost'; neu.textContent = t.neu
    neu.addEventListener('click', () => {
      form.reset(); items.forEach((li) => { li.querySelector('.bo__qty').value = 0 })
      $$('[data-preset]', form).forEach((b) => b.setAttribute('aria-pressed', 'false'))
      setWeg('abholen'); ok.hidden = true; form.hidden = false
      try { sessionStorage.removeItem(KEY) } catch (error) { console.error('[buero] reset', error) }
      form.scrollIntoView({ block: 'start' })
    })
    ok.append(h, p, ul, s, demo, neu)
    form.hidden = true; ok.hidden = false
    ok.scrollIntoView({ block: 'start' }); ok.focus({ preventScroll: true })
    try { sessionStorage.removeItem(KEY) } catch (error) { console.error('[buero] fertig', error) }
  })

  // Sprache gewechselt → Texte der Summe neu
  document.querySelectorAll('.lang button').forEach((b) => b.addEventListener('click', () => setTimeout(render, 0)))

  // Pfeil «nach oben» ausblenden, solange die Summe klebt (sonst verdeckt er «Anfrage senden»)
  const sec = document.getElementById('buero')
  if (sec && 'IntersectionObserver' in window) {
    new IntersectionObserver(([en]) => document.body.classList.toggle('bo-sichtbar', en.isIntersecting), { threshold: 0 }).observe(sec)
  }

  laden(); render()
})()
