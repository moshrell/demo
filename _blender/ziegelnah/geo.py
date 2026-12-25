"""Geometrie ohne Blender: alter Hohlziegel (Verschleiß, Poren, Abplatzer, Flechten), Moostriebe, Tropfen. Meter."""
import numpy as np
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def _h(i, j, k, s):
    n = (i * 374761393 + j * 668265263 + k * 2147483647 + s * 1274126177) & 0xffffffff
    n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff; return ((n ^ (n >> 16)) & 0xffff) / 65535.
def vnoise(P, f, s=0):
    Q = P * f + 1000; I = np.floor(Q).astype(np.int64); t = Q - I; t = t * t * t * (t * (6 * t - 15) + 10); o = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                w = (t[:, 0] if a else 1 - t[:, 0]) * (t[:, 1] if b else 1 - t[:, 1]) * (t[:, 2] if c else 1 - t[:, 2]); o = o + w * _h(I[:, 0] + a, I[:, 1] + b, I[:, 2] + c, s)
    return o * 2 - 1
def fbm(P, f, n=4, s=0, g=.5): return sum(g ** i * vnoise(P, f * 2 ** i, s + i) for i in range(n))

W, COVER, LEN, STEP, T = .235, .200, .365, .312, .0125      # Breite, Deckbreite, Länge, Deckhöhe, Dicke
def profil(x):
    u = np.linspace(-.03, W + .03, 900); z = np.where(u < .155, -.030 * np.sin(np.pi * u / .155), .025 * np.sin(np.pi * (u - .155) / .080))
    k = np.exp(-.5 * (np.arange(-40, 41) / 14.) ** 2); z = np.convolve(np.pad(z, 40, 'edge'), k / k.sum(), 'valid'); return np.interp(x, u, z)

def ziegel(seed, fein=1.0, neu=False):
    """neu: frisch gebrannt, ohne Abplatzer und Flechten, kaum Poren (Dach im Schnitt). geschlossener Körper; y = 0 Unterkante (vorn), +y Dachneigung aufwärts, z = Oberseite. Attribute je Punkt."""
    g = np.random.default_rng(seed); st = .001 / fein; x = np.linspace(0, W, int(W / st)); r = T / 2
    oben = np.concatenate([np.arange(LEN, .012, -st), np.arange(.012, r * .75, -st * .6)]); a = np.linspace(np.pi / 2, -np.pi / 2, int(20 * fein) + 4); unten = np.linspace(r * .75, LEN, 60)
    # Querschnitt in (y, n): oben, runde Nase, unten
    # Vorderkante: fast ebene Stirn, oben 2,6 mm und unten 1,6 mm abgenutzt
    ro, ru = .0026, .0016; w1 = np.linspace(np.pi / 2, 0, 9); w2 = np.linspace(0, -np.pi / 2, 7); gl = np.linspace(-ro, -T + ru, int(16 * fein))[1:-1]
    Y = np.concatenate([oben[oben > ro], ro - ro * np.cos(w1), 0 * gl, ru - ru * np.cos(w2), np.linspace(ru, LEN, 60)[1:]]); N = np.concatenate([0 * oben[oben > ro], ro * np.sin(w1) - ro, gl, -T + ru + ru * np.sin(w2), np.full(59, -T)]); no = (oben > ro).sum(); nm = 16 + len(gl); art = np.concatenate([np.zeros(no), np.ones(nm), np.full(59, 2.)])
    X, YY = np.meshgrid(x, Y, indexing='ij'); NN = np.broadcast_to(N, X.shape); ART = np.broadcast_to(art, X.shape); z = profil(x); dz = np.gradient(z, x); nx, nz = -dz / np.hypot(1, dz), 1 / np.hypot(1, dz)
    P = np.stack([X + nx[:, None] * NN, YY, z[:, None] + nz[:, None] * NN], -1).reshape(-1, 3)
    m, n = X.shape; q = np.arange(m * n).reshape(m, n); F = np.stack([q[:-1, :-1], q[1:, :-1], q[1:, 1:], q[:-1, 1:]], -1).reshape(-1, 4)
    S = P + seed * 3.17; X, YY, ART = X.ravel(), YY.ravel(), ART.ravel(); top = ART < 2
    # Normale des Rohlings
    def normal(P):
        G = P.reshape(m, n, 3); a, b = np.gradient(G, axis=0), np.gradient(G, axis=1); v = np.cross(b, a).reshape(-1, 3); return v / (np.linalg.norm(v, axis=1, keepdims=True) + 1e-12)
    Nn = normal(P); mit = np.einsum('ij,ij->i', Nn[(ART == 0)][:100], np.array([[0, 0, 1.]] * 100)).mean()
    if mit < 0: Nn = -Nn; F = F[:, ::-1]
    d = .0008 * fbm(S, 11, 2, 1) + .00010 * fbm(S, 70, 3, 5) + .00016 * fbm(S, 480, 2, 9)
    d += .00022 * fbm(S * [1, .06, 1], 260, 2, 12) * (ART == 0)                                      # Ziehspuren vom Strangpressen
    # Poren und kleine Krater
    pit = np.zeros(len(P)); k = 45 if neu else 230
    from scipy.spatial import cKDTree
    c = P[g.choice(np.flatnonzero(top), k)]; rad = .0007 + .0026 * g.random(k) ** 4; tr = cKDTree(P)
    for cc, rr in zip(c, rad):
        i = tr.query_ball_point(cc, rr * 1.7); e = np.linalg.norm(P[i] - cc, axis=1) / rr * (1 + .35 * fbm(S[i], 500, 1, 3)); d[i] -= rr * .36 * (1 - ss(.35, 1.15, e)); pit[i] = np.maximum(pit[i], 1 - ss(.5, 1.2, e))
    # Abplatzer an der Vorderkante: Kugeln mit rauem Rand
    bruch = np.zeros(len(P))
    for j in range(0 if neu else g.integers(4, 8)):
        rr = g.uniform(.004, .011) if j else g.uniform(.010, .017); cc = np.array([g.uniform(.01, W - .01), -rr * .42, 0]); cc[2] = profil(cc[0]) + g.choice([0., -T * .9], p=[.75, .25]) + rr * .25
        e = np.linalg.norm(P - cc, axis=1) - rr * (1 + .30 * fbm(S, 130, 3, 40 + j)); t = np.clip(-e, 0, .006); v = (P - cc) / (np.linalg.norm(P - cc, axis=1, keepdims=True) + 1e-9); P = P + v * t[:, None]; bruch = np.maximum(bruch, ss(.0000, .0012, t))
    # Flechten: Krusten mit lappigem Rand
    fl = np.zeros(len(P)); fo = np.zeros(len(P)); ti = np.flatnonzero(top); gruppen = P[g.choice(ti, 4)]
    for j in range(0 if neu else g.integers(34, 60)):
        cc = P[g.choice(ti)] if j % 3 == 0 else None
        if cc is None: q0 = gruppen[g.integers(4)] + g.normal(0, .017, 3); cc = P[tr.query(q0)[1]] if g.random() < .9 else P[g.choice(ti)]
        rr = .0014 + .013 * g.random() ** 2.6; nah = np.linalg.norm(P - cc, axis=1); i = np.flatnonzero(nah < rr * 1.7)
        if not len(i): continue
        e = nah[i] / rr + .42 * fbm(S[i], .9 / rr, 4, 60 + j, .62); w = (1 - ss(.80, 1.0, e)) * (.80 + .2 * ss(.4, .85, e)); w *= 1 - .75 * ss(.25, .6, fbm(S[i], 150, 3, 77)) * (rr > .006)
        if j % 6 == 0: fo[i] = np.maximum(fo[i], w)
        else: fl[i] = np.maximum(fl[i], w)
    kr = np.abs(fbm(S, 520, 2, 90)); f = np.maximum(fl, fo); d += f * (.0006 + .0017 * kr + .0007 * fbm(S, 210, 2, 95)); d *= (1 - .6 * bruch); d += bruch * (.0011 * fbm(S, 190, 4, 33, .62))
    P = P + Nn * (d * top)[:, None]
    # Wölbung des Brandes, jeder etwas anders
    P[:, 2] += g.normal(0, .0016) * (X / W - .5) * (YY / LEN) * 4 + g.normal(0, .0012) * np.cos(np.pi * YY / LEN)
    alg = np.clip(.46 + .34 * fbm(S * [1, .35, 1], 26, 5, 21, .66) + .35 * np.clip(-profil(X) / .03, -.3, 1), 0, 1)
    return dict(v=P, f=F, a=dict(poren=pit, bruch=bruch, flechte=fl, orange=fo, alge=alg, kante=(ART == 1) * 1.))

def trieb(seed):
    """Moostrieb: Stängel mit spiralig stehenden Blättchen (Länge ~1, wird skaliert). u = Höhe am Trieb"""
    g = np.random.default_rng(seed); nl = 34; V, F, U = [], [], []; biege = g.normal(0, .16, 2); o = 0
    for i in range(nl):
        s = .10 + .90 * i / (nl - 1); c = np.array([biege[0] * s * s, biege[1] * s * s, s * .92]); th = i * 2.39996 + g.normal(0, .15); auf = np.radians(18 + 50 * s ** 2.4 + g.normal(0, 7)); h = np.array([np.cos(th), np.sin(th), 0]); d = h * np.cos(auf) + np.array([0, 0, 1.]) * np.sin(auf)
        l = .42 * (1 - .35 * s) * g.uniform(.8, 1.15); w = np.cross(d, [0, 0, 1.]); w /= np.linalg.norm(w); n = np.cross(w, d); b = .062 * g.uniform(.85, 1.15)
        t = np.array([0, .22, .55, .82, 1.]); br = np.array([.55, 1., .82, .42, .03]) * b; kr = -.16 * t ** 2 * l; m = c + d * (t * l)[:, None] + n * kr[:, None]
        L, R = m + w * br[:, None] + n * (.45 * br)[:, None], m - w * br[:, None] + n * (.45 * br)[:, None]; V.append(np.concatenate([L, m, R]))
        for k in range(4): F += [[o + k, o + 5 + k, o + 6 + k, o + 1 + k], [o + 5 + k, o + 10 + k, o + 11 + k, o + 6 + k]]
        U.append(np.tile(s * .8 + .2 * t, 3)); o += 15
    return dict(v=np.concatenate(V), f=np.array(F), a=dict(u=np.concatenate(U)))

def rohr(P, r, k=7):
    P = np.asarray(P, float); r = np.broadcast_to(r, len(P)); t = np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); a = np.cross(t, [.3, .9, .2]); a /= np.linalg.norm(a, axis=1, keepdims=True); b = np.cross(t, a); th = np.linspace(0, 2 * np.pi, k, endpoint=False)
    V = P[:, None] + r[:, None, None] * (a[:, None] * np.cos(th)[None, :, None] + b[:, None] * np.sin(th)[None, :, None]); q = np.arange(len(P) * k).reshape(-1, k); F = np.stack([q[:-1], np.roll(q, -1, 1)[:-1], np.roll(q, -1, 1)[1:], q[1:]], -1).reshape(-1, 4); return V.reshape(-1, 3), F
def sporn(seed):
    """Sporenkapsel auf dünnem Stiel, Höhe ~1; u: 0 Stiel, 1 Kapsel"""
    g = np.random.default_rng(seed); s = np.linspace(0, 1, 26); b = g.normal(0, .13, 2); nick = g.uniform(.05, .16); P = np.stack([b[0] * s ** 2 + nick * ss(.8, 1, s) * .7, b[1] * s ** 2, s - nick * .5 * ss(.86, 1, s)], -1)
    r = np.where(s < .80, .0085, .0085 + .030 * np.sin(np.pi * np.clip((s - .80) / .19, 0, 1)) ** .7); r[-1] = .003; V, F = rohr(P, r, 8); return dict(v=V, f=F, a=dict(u=np.repeat(ss(.78, .84, s), 8)))
def tropfen(h=1.35, m=28, n=26):
    """hängender Tropfen, Radius ~1, Aufhängung bei z = 0, hängt nach -z"""
    a = np.linspace(-np.pi / 2, .72, n - 8); u = np.linspace(0, 1, 9)[1:]; r0, z0 = np.cos(.72), np.sin(.72); r = np.concatenate([np.cos(a), r0 + (.62 - r0) * ss(0, .6, u) + .12 * u ** 3])[::-1]; z = np.concatenate([np.sin(a), z0 + (h - z0) * u])[::-1] - h; th = np.linspace(0, 2 * np.pi, m, endpoint=False)
    V = np.stack([r[:, None] * np.cos(th), r[:, None] * np.sin(th), np.repeat(z[:, None], m, 1)], -1).reshape(-1, 3); q = np.arange(n * m).reshape(n, m); F = np.stack([q[:-1], q[1:], np.roll(q, -1, 1)[1:], np.roll(q, -1, 1)[:-1]], -1).reshape(-1, 4); return dict(v=V, f=F, a={})
def kuppe(m=20, n=9):
    """liegender Wassertropfen: flache Kuppe, Radius 1, Höhe .55, unten geschlossen"""
    e = np.linspace(-.35, np.pi / 2, n); th = np.linspace(0, 2 * np.pi, m, endpoint=False); V = np.stack([np.cos(e)[:, None] * np.cos(th), np.cos(e)[:, None] * np.sin(th), np.repeat((np.sin(e) * .55)[:, None], m, 1)], -1).reshape(-1, 3); q = np.arange(n * m).reshape(n, m); F = np.stack([q[:-1], np.roll(q, -1, 1)[:-1], np.roll(q, -1, 1)[1:], q[1:]], -1).reshape(-1, 4); return dict(v=V, f=F, a={})
