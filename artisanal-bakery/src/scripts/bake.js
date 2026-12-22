// Hero: ein Foto-Croissant, das lebt. Zwei freigestellte Fotos (roh, gebacken) plus daraus gerechnete Reliefkarten
// (tools/croissant-karten.py): Licht wandert ueber Kruste und Schichten, Dampf steigt auf, Kruemel schweben.
// Ablauf beim Scrollen: heiss aus dem Ofen -> 48 Stunden zurueck -> Teig -> Reife (Tag und Nacht) -> Ofen -> fertig.

const VERT = `attribute vec2 aPos; void main(){ gl_Position = vec4(aPos, 0., 1.); }`;

const FRAG = `
precision highp float;
uniform sampler2D uA, uB, uNA, uNB, uK, uN;
uniform vec2 uRes, uC, uTilt;
uniform vec3 uL, uKey;
uniform float uDpr, uS, uRot, uG, uP, uT, uSteam, uGlow, uCrumb;
const vec2 IMG = vec2(1376., 768.);
const vec2 MID = vec2(690., 405.);

float ns(vec2 p){ return texture2D(uN, p / 64.).r; }
float fbm(vec2 p){ return ns(p) * .55 + ns(p * 2.03 + 17.) * .28 + ns(p * 4.1 + 5.) * .17; }

void main(){
  vec2 P = vec2(gl_FragCoord.x, uRes.y - gl_FragCoord.y) / uDpr;      // CSS-Pixel, y nach unten
  vec2 rel = P - uC;
  float c = cos(uRot), s = sin(uRot);
  mat2 toImg = mat2(c, -s, s, c);                                     // Bildschirm -> Foto
  vec2 q = toImg * rel / uS;                                          // Foto-Pixel ab Mitte, ohne Aufgehen
  vec2 uv = (q / uG + MID) / IMG;

  // Hitze flimmert im Ofen
  float heat = sin(3.14159 * uP);
  uv += (vec2(fbm(uv * 9. + uT * .5), fbm(uv * 9. - uT * .4 + 31.)) - .5) * .008 * heat;

  vec3 ra = texture2D(uNA, uv).rgb, rb = texture2D(uNB, uv).rgb;
  vec3 A = texture2D(uA, uv).rgb, B = texture2D(uB, uv).rgb;

  // Braeunung: Kanten und Spitzen zuerst, ausgefranst wie echte Kruste; dazwischen goldgelb
  float d = length((uv - MID / IMG) * vec2(1.55, 1.7));
  float t = fbm(uv * vec2(16., 9.)) * .62 + (.62 - d) * .42;
  float front = uP * 1.35 - .16;
  float m = smoothstep(t - .13, t + .13, front);
  float gold = smoothstep(t - .55, t - .05, front) * (1. - m);
  vec3 dough = A * mix(vec3(1.), vec3(1.14, .8, .42), gold);
  vec3 col = mix(dough, B, m);
  float mask = mix(ra.b, rb.b, m);
  col /= max(mask, .3);                                               // Freisteller-Kante ohne dunklen Saum
  mask = smoothstep(.4, .98, mask);
  vec3 n = vec3(mix(ra.rg, rb.rg, m) * 2. - 1., 0.);
  n.y = -n.y;
  n.z = sqrt(max(1. - dot(n.xy, n.xy), .04));
  n = normalize(n);

  // wanderndes Licht, in die Lage des Fotos gedreht
  vec3 L = normalize(vec3(toImg * uL.xy, uL.z));
  float dif = max(dot(n, L), 0.);
  float edge = mix(.55, 1., smoothstep(.15, .7, n.z));
  col = mix(col, col * col * (3. - 2. * col), .45);                   // Kontrast der Kruste
  vec3 lit = col * (.34 + uKey * 1.02 * dif) * edge;
  vec3 h = normalize(L + vec3(0., 0., 1.));
  float gloss = mix(.02, smoothstep(.12, .5, B.r - B.b) * .85 + .1, m);
  float sp = pow(max(dot(n, h), 0.), 46.);
  lit += uKey * vec3(1., .9, .74) * sp * gloss * .42;
  // Ofenlicht streift die Unterkante
  vec2 down = toImg * vec2(.25, 1.);
  float rim = pow(1. - n.z, 1.6) * max(dot(normalize(n.xy + 1e-4), normalize(down)), 0.);
  lit += vec3(1., .42, .1) * rim * uGlow * .7;
  lit += vec3(1., .4, .08) * m * (1. - m) * 4. * .2 * heat;           // Glut an der Braeunungskante

  // Raum: Ofenschein hinter dem Croissant, laeuft weich auf den Seitenhintergrund aus
  float R = length(rel / (uS * vec2(720., 470.)));
  float flick = .92 + .08 * sin(uT * 1.7) + .05 * sin(uT * 4.3);
  vec3 bg = vec3(.62, .25, .055) * exp(-R * R * 1.7) * uGlow * flick * .62;
  bg += vec3(.10, .13, .19) * exp(-R * R * 1.3) * (1. - uGlow) * .55 * uKey.b;

  // Dampf: steigt immer senkrecht, liegt zum Teil vor der Kruste
  float st = 0.;
  if (uSteam > .01) {
    vec2 g = rel / (uS * 100.);
    float up = -g.y;
    vec2 w = vec2(fbm(vec2(g.x * 1.1, g.y * .55 + uT * .55)), fbm(vec2(g.x * 1.1 + 40., g.y * .5 + uT * .5))) - .5;
    g += w * vec2(2.6, 1.2) * smoothstep(-.6, 3.5, up);
    float a = fbm(vec2(g.x * 2.3 + sin(up * .6 + uT * .3) * .5, g.y * .62 + uT * 1.15));
    float b = fbm(vec2(g.x * 4.6 + 13., g.y * 1.1 + uT * 1.7));
    float body = smoothstep(.44, .86, a) * .75 + smoothstep(.5, .9, a * b * 2.) * .7;
    st = body * exp(-g.x * g.x * .11) * smoothstep(-1., .9, up) * smoothstep(5.6, 1.6, up) * uSteam;
  }

  vec3 o = mix(bg + st * vec3(.42, .36, .3) * .62, lit, mask);
  o += st * mask * vec3(.4, .33, .26) * .3;

  // Kruemel: drei Gruppen, jede schwebt fuer sich und naeher an der Kamera
  if (uCrumb > .01) {
    vec2 k = (q + MID) / IMG - .5;
    float id = step(0., k.x) + 2. * step(.15, k.y);
    vec2 off = vec2(sin(uT * .45 + id * 2.1), cos(uT * .37 + id * 1.7)) * vec2(.007, .014) + uTilt * .012 * (1. + id * .5);
    vec2 ku = k * mix(.72, 1., uCrumb) + .5 + off;
    o += texture2D(uK, ku).rgb * uCrumb * (.75 + .5 * dif) * 1.25;
  }

  // Rand: laeuft oben unter der Kopfzeile und unten zur Seite hin exakt auf #0A0A0A aus
  float y = P.y * uDpr / uRes.y;
  o *= mix(smoothstep(1., .9, y), 1., mask * .85);
  o = mix(o, 1. - exp(-(o - .62) * 1.6) * .38, step(.62, o));          // nur Spitzlichter weich begrenzen
  o += (fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233)) + uT) * 43758.5453) - .5) * .018 * smoothstep(.0, .12, o.r);
  gl_FragColor = vec4(o * .961 + .0392, 1.);
}`;

function compile(gl, type, src) {
  const sh = gl.createShader(type);
  gl.shaderSource(sh, src);
  gl.compileShader(sh);
  if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(sh));
  return sh;
}

function loadImage(src) {
  return new Promise((res, rej) => {
    const i = new Image();
    i.onload = () => res(i);
    i.onerror = rej;
    i.src = src;
  });
}

const MX = 690, MY = 405, HALF_W = 446, HALF_H = 232; // Croissant im Foto: Mitte und halbe Ausdehnung
const RAD = Math.PI / 180;
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const sstep = (a, b, x) => { const t = clamp((x - a) / (b - a)); return t * t * (3 - 2 * t); };
const mix = (a, b, t) => a + (b - a) * t;
const ext = (deg) => { const s = Math.sin(deg * RAD), c = Math.cos(deg * RAD); return { w: Math.hypot(HALF_W * c, HALF_H * s), h: Math.hypot(HALF_W * s, HALF_H * c) }; };

export function initBake(root) {
  const canvas = root.querySelector('[data-bake-canvas]');
  const box = root.querySelector('.hero__stick');
  const fallback = root.querySelector('[data-bake-fallback]');
  const fbRaw = fallback.querySelector('[data-fb-raw]'), fbBaked = fallback.querySelector('img');
  const clock = root.querySelector('[data-clock]');
  const stages = [...root.querySelectorAll('[data-stage]')];
  const callouts = [...root.querySelectorAll('[data-callout]')];
  const text = root.querySelector('.hero__text'), buy = root.querySelector('.buy');
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const HOURS = Number(root.dataset.hours || 48);
  const html = document.documentElement;

  let current = 0, draw = null, raf = 0;
  const readProgress = () => {
    if (reduce) return 0;
    const r = root.getBoundingClientRect(), span = r.height - window.innerHeight;
    // Die letzten ~14 % der Scrollstrecke halten das fertige Bild, damit die Beschriftungen lesbar sind
    return span > 0 ? clamp(-r.top / span / .86) : 0;
  };

  /* Lage des Croissants je Abschnitt: gemessen am echten Layout, damit es Text und Karte nicht verdeckt */
  let cache = null, key = '';
  function views() {
    const W = box.clientWidth, H = Math.max(1, box.clientHeight);
    const k = [W, H, text.offsetHeight, buy.offsetHeight].join('x');
    if (cache && k === key) return cache;
    key = k;
    const fit = (rot, cx, cy, w, h) => { const e = ext(rot); return { x: cx, y: cy, s: Math.min(w / 2 / e.w, h / 2 / e.h), r: rot * RAD }; };
    if (W / H < 1.1) {
      const intro = root.querySelector('.hero__intro');
      const top = intro.offsetTop + text.offsetHeight, bottom = intro.offsetTop + intro.offsetHeight - buy.offsetHeight;
      const band = bottom - top, rot = band / W > .72 ? -34 : band / W > .55 ? -24 : -14;
      cache = {
        intro: fit(rot, W * .5, (top + bottom) / 2, W * 1.24, band + 8),
        stage: fit(-13, W * .5, (H - 100) / 2, W * 1.02, Math.min(H * .4, H - 480)), // zwischen Uhr und Text
        done: fit(-7, W * .5, H * .4, W * 1.04, H * .5),
      };
    } else {
      cache = {
        intro: fit(-17, W * .71, H * .53, W * .62, H * .92),
        stage: fit(-10, W * .69, H * .52, W * .58, H * .8),
        done: H < 480 ? fit(-8, W * .7, H * .54, W * .56, H * .8) : W < 1100 ? fit(0, W * .5, H * .42, W * .7, H * .5) : fit(0, W * .5, H * .5, W * .56, H * .58),
      };
    }
    return cache;
  }

  function state(p) {
    const v = views(), a = sstep(.05, .2, p), z = sstep(.87, .97, p);
    const v2 = {}; for (const n of ['x', 'y', 's', 'r']) v2[n] = mix(mix(v.intro[n], v.stage[n], a), v.done[n], z);
    const back = 1 - sstep(.05, .18, p);          // Zeit laeuft zurueck
    const bake = Math.max(back, sstep(.63, .84, p));
    const hours = p < .2 ? HOURS * back : p < .42 ? mix(0, 8, clamp((p - .2) / .22)) : p < .62 ? mix(8, 46, clamp((p - .42) / .2)) : mix(46, HOURS, clamp((p - .62) / .2));
    const rise = sstep(.42, .62, p);              // Teig geht auf
    const grow = Math.max(mix(.86, 1, rise) + .06 * bake, 1.06 * back);
    return { ...v2, bake, hours, grow, night: sstep(.42, .45, p) * (1 - sstep(.6, .64, p)), steam: sstep(.72, .98, bake), glow: Math.max(.22 * (1 - sstep(.4, .46, p)), sstep(.0, .5, bake) * .95, .04) };
  }

  function ui(p, st) {
    if (clock) clock.textContent = String(Math.round(st.hours)).padStart(2, '0');
    const idx = p < .08 ? -1 : p < .2 ? 0 : p < .42 ? 1 : p < .63 ? 2 : 3;
    stages.forEach((el, i) => el.classList.toggle('is-on', i === idx && p < .9));
    root.classList.toggle('is-done', p >= .91);
    root.classList.toggle('intro-gone', p > .07);
    html.classList.toggle('hero-intro', p <= .07 && root.getBoundingClientRect().bottom > 80);
    root.style.setProperty('--sp', clamp((p - .2) / .64).toFixed(3));
    root.style.setProperty('--intro', (1 - sstep(.0, .06, p)).toFixed(3));
    root.style.setProperty('--co', (sstep(.05, .09, p) * (1 - sstep(.86, .91, p))).toFixed(3));
    if (!fallback.hidden) {
      root.style.setProperty('--fb', `translate(${(st.x - MX).toFixed(1)}px, ${(st.y - MY).toFixed(1)}px) rotate(${st.r.toFixed(4)}rad) scale(${(st.s * st.grow).toFixed(4)})`);
      fbRaw.style.opacity = (1 - st.bake).toFixed(3); fbBaked.style.opacity = st.bake.toFixed(3);
    }
    if (p > .85) {
      const k = st.s * st.grow, c = Math.cos(st.r), s = Math.sin(st.r);
      callouts.forEach((el) => {
        const dx = (Number(el.dataset.ix) - MX) * k, dy = (Number(el.dataset.iy) - MY) * k;
        const x = st.x + dx * c - dy * s, y = st.y + dx * s + dy * c;
        el.style.setProperty('--x', x.toFixed(1) + 'px');
        el.style.setProperty('--y', y.toFixed(1) + 'px');
        el.style.setProperty('--llen', Math.max(40, x - (st.x - HALF_W * k) + 18).toFixed(0) + 'px');
        el.style.setProperty('--len', Math.max(40, box.clientHeight - y - 74).toFixed(0) + 'px');
      });
    }
  }

  /* Licht folgt Maus oder Neigung, sonst wandert es von selbst */
  let tx = 0, ty = 0, mx = 0, my = 0;
  if (!reduce && matchMedia('(hover: hover) and (pointer: fine)').matches) {
    addEventListener('pointermove', (e) => { tx = (e.clientX / innerWidth - .5) * 2; ty = (e.clientY / innerHeight - .5) * 2; }, { passive: true });
  }

  let t0 = 0, last = 0, slow = 0, seen = 0, dprCap = 1.75;
  function render(now) {
    const p = current, st = state(p);
    ui(p, st);
    if (!draw) return;
    if (!t0) t0 = now;
    const t = reduce ? 6 : (now - t0) / 1000;
    mx += (tx - mx) * .06; my += (ty - my) * .06;
    // Auftakt: Licht streicht einmal ueber die Kruste
    const open = reduce ? 1 : sstep(0, 2.6, t);
    let lx = mix(-2.2, -.35, open) + Math.sin(t * .5) * .42 * open + mx * .9;
    let ly = -.95 + Math.cos(t * .37) * .18 + my * .5;
    let key = [1.12, 1.04, .94];
    if (st.night > 0) { // zwei Tage: Sonne zieht, Nacht ist kuehl und dunkel
      const day = (st.hours / 24) * Math.PI * 2, up = .5 + .5 * Math.cos(day);
      lx = mix(lx, Math.sin(day) * 1.5, st.night); ly = mix(ly, -.7, st.night);
      const c = [mix(.34, 1.1, up), mix(.44, 1.02, up), mix(.66, .92, up)];
      key = key.map((v, i) => mix(v, c[i], st.night));
    }
    draw(st, t, [lx, ly, .85], key, [mx, my]);
  }
  function frame(now) {
    raf = requestAnimationFrame(frame);
    const target = readProgress(), dt = now - last;
    // Ruhe: rund 30 Bilder pro Sekunde reichen fuer Dampf und Licht, schont Akku und Grafikchip
    if (Math.abs(target - current) < .0004 && (dt < 30 || !draw)) return;
    last = now;
    current += (target - current) * (1 - Math.exp(-Math.min(dt, 60) / 110));
    if (Math.abs(target - current) < .0003) current = target;
    render(now);
    // zu langsam: Aufloesung schrittweise senken
    if (draw && ++seen > 12 && dt < 250) {
      slow = slow * .92 + dt * .08;
      if (slow > 42 && dprCap > .8 && seen % 24 === 0) { dprCap = Math.max(.8, dprCap - .3); resize(); }
    }
  }
  const start = () => { if (raf) return; if (reduce) { render(performance.now()); return; } last = performance.now(); raf = requestAnimationFrame(frame); };
  const stop = () => { cancelAnimationFrame(raf); raf = 0; };

  let resize = () => {};
  addEventListener('resize', () => { cache = null; resize(); if (!raf) render(performance.now()); });
  document.fonts?.ready.then(() => { cache = null; if (!raf) render(performance.now()); });
  html.classList.add('hero-intro');
  current = readProgress();
  render(performance.now());
  new IntersectionObserver(([en]) => { if (en.isIntersecting) start(); else { stop(); html.classList.remove('hero-intro'); } }).observe(root);

  const gl = canvas.getContext('webgl', { antialias: false, alpha: false, powerPreference: 'default' });
  // Ohne Grafikchip (Software-Rendering, z. B. Messroboter oder sehr alte Geraete) bleibt das Standbild
  const software = (() => {
    const info = gl && gl.getExtension('WEBGL_debug_renderer_info');
    return !!info && /swiftshader|llvmpipe|softpipe|software|basic render/i.test(String(gl.getParameter(info.UNMASKED_RENDERER_WEBGL)));
  })();
  if (!gl || software) { canvas.hidden = true; return; }
  const useStill = () => { draw = null; fallback.hidden = false; root.classList.remove('is-ready'); if (!raf) render(performance.now()); };

  let imgs = null;
  function setup() {
    try {
      const prog = gl.createProgram();
      gl.attachShader(prog, compile(gl, gl.VERTEX_SHADER, VERT));
      gl.attachShader(prog, compile(gl, gl.FRAGMENT_SHADER, FRAG));
      gl.linkProgram(prog);
      if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(prog));
      gl.useProgram(prog);
      gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
      const loc = gl.getAttribLocation(prog, 'aPos');
      gl.enableVertexAttribArray(loc);
      gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
      const u = (n) => gl.getUniformLocation(prog, n);
      const tex = (name, unit, fill, wrap) => {
        gl.activeTexture(gl.TEXTURE0 + unit);
        gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
        fill();
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, wrap);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, wrap);
        gl.uniform1i(u(name), unit);
      };
      ['uA', 'uB', 'uNA', 'uNB', 'uK'].forEach((n, i) => tex(n, i, () => gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, imgs[i]), gl.CLAMP_TO_EDGE));
      // Rauschen: 64er-Gitter, viermal feiner und weich interpoliert, kachelbar
      const N = 64, F = 4, g = Float32Array.from({ length: N * N }, () => Math.random()), px = new Uint8Array((N * F) ** 2);
      for (let y = 0; y < N * F; y++) for (let x = 0; x < N * F; x++) {
        const X = x / F, Y = y / F, i = X | 0, j = Y | 0, fx = sstep(0, 1, X - i), fy = sstep(0, 1, Y - j);
        const at = (a, b) => g[((b + N) % N) * N + ((a + N) % N)];
        px[y * N * F + x] = 255 * mix(mix(at(i, j), at(i + 1, j), fx), mix(at(i, j + 1), at(i + 1, j + 1), fx), fy);
      }
      tex('uN', 5, () => gl.texImage2D(gl.TEXTURE_2D, 0, gl.LUMINANCE, N * F, N * F, 0, gl.LUMINANCE, gl.UNSIGNED_BYTE, px), gl.REPEAT);

      const U = Object.fromEntries(['uRes', 'uC', 'uTilt', 'uL', 'uKey', 'uDpr', 'uS', 'uRot', 'uG', 'uP', 'uT', 'uSteam', 'uGlow', 'uCrumb'].map((n) => [n, u(n)]));
      resize = () => {
        const dpr = Math.min(window.devicePixelRatio || 1, dprCap);
        const w = Math.round(canvas.clientWidth * dpr), h = Math.round(canvas.clientHeight * dpr);
        if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; }
        gl.viewport(0, 0, w, h);
        gl.uniform2f(U.uRes, w, h);
        gl.uniform1f(U.uDpr, dpr);
      };
      resize();
      draw = (st, t, L, key, tilt) => {
        gl.uniform2f(U.uC, st.x + tilt[0] * 6, st.y + tilt[1] * 4);
        gl.uniform2f(U.uTilt, tilt[0], tilt[1]);
        gl.uniform3f(U.uL, L[0], L[1], L[2]);
        gl.uniform3f(U.uKey, key[0], key[1], key[2]);
        gl.uniform1f(U.uS, st.s); gl.uniform1f(U.uRot, st.r); gl.uniform1f(U.uG, st.grow);
        gl.uniform1f(U.uP, st.bake); gl.uniform1f(U.uT, t % 600);
        gl.uniform1f(U.uSteam, st.steam); gl.uniform1f(U.uGlow, st.glow); gl.uniform1f(U.uCrumb, st.steam);
        gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
      };
      t0 = 0;
      render(performance.now());
      root.classList.add('is-ready');
      setTimeout(() => { if (draw) fallback.hidden = true; }, 600);
    } catch (err) {
      console.warn('[bake] Standbild statt WebGL:', err);
      useStill();
    }
  }
  // Handy: Kontext kann beim Wechsel in eine andere App verloren gehen. Dann Standbild, bei Rueckkehr neu aufbauen.
  canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); useStill(); });
  canvas.addEventListener('webglcontextrestored', () => { if (imgs) setup(); });

  const src = canvas.dataset.img;
  Promise.all(['raw', 'baked', 'raw-relief', 'baked-relief', 'kruemel'].map((n) => loadImage(`${src}croissant-${n}.webp`)))
    .then((list) => { imgs = list; setup(); })
    .catch((err) => console.warn('[bake] Bilder', err));
}
