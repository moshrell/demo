// Geräusche, im Browser erzeugt (keine Dateien). Standardmäßig aus, Schalter im Spiel.
export function baueTon() {
  let ctx = null, an = false, n = null;
  function init() {
    ctx = new (window.AudioContext || window.webkitAudioContext)();
    const aus = ctx.createGain(); aus.gain.value = 0; aus.connect(ctx.destination);
    const tief = ctx.createBiquadFilter(); tief.type = 'lowpass'; tief.frequency.value = 500; const motor = ctx.createGain(); motor.gain.value = 0.11; tief.connect(motor).connect(aus);
    const o1 = ctx.createOscillator(), o2 = ctx.createOscillator(); o1.type = 'sawtooth'; o2.type = 'square'; const g2 = ctx.createGain(); g2.gain.value = 0.4; o1.connect(tief); o2.connect(g2).connect(tief); o1.start(); o2.start();
    const buf = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate), d = buf.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
    const kanal = (typ, f, q) => { const s = ctx.createBufferSource(); s.buffer = buf; s.loop = true; const b = ctx.createBiquadFilter(); b.type = typ; b.frequency.value = f; b.Q.value = q; const g = ctx.createGain(); g.gain.value = 0; s.connect(b).connect(g).connect(aus); s.start(); return { b, g }; };
    n = { aus, tief, o1, o2, reifen: kanal('bandpass', 1500, 5), wind: kanal('lowpass', 700, 0.4), schub: kanal('bandpass', 500, 0.8) };
  }
  const zu = (p, v, t = 0.05) => p.setTargetAtTime(v, ctx.currentTime, t);
  return {
    get an() { return an; },
    schalte(v) { an = v; try { if (an && !ctx) init(); if (ctx) { if (an) ctx.resume(); zu(n.aus.gain, an ? 0.8 : 0, 0.06); } } catch (e) { an = false; console.error('[quersteher] Ton', e); } },
    update(c, laeuft) {
      if (!an || !ctx) return; const v = laeuft ? Math.abs(c.fwd) : 0, g = 0.55 + (v % 95) / 95 * 0.75, f = 46 + 46 * g + v * 0.1;
      zu(n.o1.frequency, f); zu(n.o2.frequency, f * 0.5); zu(n.tief.frequency, 260 + v * 3.4 + (c.boost > 0 ? 700 : 0)); zu(n.reifen.g.gain, laeuft ? Math.min(0.16, Math.max(0, Math.abs(c.ang) - 0.13) * 0.5) : 0); zu(n.reifen.b.frequency, 1150 + Math.abs(c.ang) * 900); zu(n.wind.g.gain, v / 390 * 0.09); zu(n.schub.g.gain, laeuft && c.boost > 0 ? 0.2 : 0, 0.08);
    },
    piep(f = 660, d = 0.12) { if (!an || !ctx) return; const o = ctx.createOscillator(), g = ctx.createGain(); o.type = 'square'; o.frequency.value = f; g.gain.setValueAtTime(0.09, ctx.currentTime); g.gain.exponentialRampToValueAtTime(0.0001, ctx.currentTime + d); o.connect(g).connect(n.aus); o.start(); o.stop(ctx.currentTime + d); },
    ende() { try { ctx?.close(); } catch (e) { console.error('[quersteher] Ton', e); } ctx = null; },
  };
}
