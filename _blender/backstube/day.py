"""Tagesverlauf 4:30 -> 18:30: Lichtkurven, Sonnenstand, Brot, Dampf, Lichtspuren.
Gemeinsam für scene.py (Licht der Personen-Ebenen) und compose.py (Mischung der Pässe)."""
import math
import numpy as np


def H(h, m=0):
    return h * 60 + m


T0, T1 = H(4, 30), H(18, 30)


def curve(t, keys):
    xs = [k[0] for k in keys]
    v = np.array([k[1] for k in keys], np.float32)
    if v.ndim == 1:
        return float(np.interp(t, xs, v))
    return np.array([np.interp(t, xs, v[:, i]) for i in range(v.shape[1])], np.float32)


SKY = [(H(4, 30), (0.04, 0.085, 0.24)), (H(5, 30), (0.07, 0.13, 0.30)), (H(6, 30), (0.62, 0.40, 0.46)),
       (H(8), (1.05, 1.0, 0.95)), (H(11), (1.35, 1.35, 1.38)), (H(15), (1.25, 1.2, 1.12)),
       (H(17), (0.95, 0.60, 0.50)), (H(18, 30), (0.09, 0.15, 0.40))]
LAMPS = [(H(4, 30), 0.0), (H(5, 38), 0.04), (H(5, 55), 1.0), (H(8), 0.85), (H(11), 0.55), (H(15), 0.62), (H(17), 0.9), (H(18, 30), 1.0)]
LAMP_K = 0.82
OVEN = [(H(4, 30), 1.7), (H(7), 1.1), (H(9), 0.55), (H(13, 20), 0.45), (H(14), 0.9), (H(15), 0.4), (H(18, 30), 0.3)]
STREET = [(H(4, 30), 1.0), (H(6), 0.8), (H(7), 0.0), (H(17, 15), 0.0), (H(18, 30), 1.0)]
SUNW = [(H(6, 10), 0.0), (H(7), 0.35), (H(8), 0.75), (H(11), 1.0), (H(15), 0.9), (H(17), 0.55), (H(17, 50), 0.0)]
SUNC = [(H(6, 30), (1.0, 0.45, 0.22)), (H(9), (1.0, 0.78, 0.52)), (H(12), (1.0, 0.92, 0.80)), (H(15), (1.0, 0.80, 0.55)), (H(17, 30), (1.0, 0.42, 0.20))]
SUN_K = 1.7
EXPO = [(H(4, 30), 2.1), (H(5, 30), 1.4), (H(8), 0.95), (H(11), 0.82), (H(15), 0.9), (H(18, 30), 1.1)]
# Sonnenstände der Pässe: (Azimut von +Y Richtung +X, Höhe) in Grad, gleichmäßig 6:30 -> 17:40
SUNS = [(22, 14), (35.5, 23), (50, 31), (65.5, 35.5), (82, 32), (96.5, 22.5), (109, 13)]
SUN_T = np.linspace(H(6, 30), H(17, 40), len(SUNS))

# Brot: wie voll jede Gruppe ist (0 leer, 1 voll)
FILL = {
    'rack':     [(H(4, 30), 0.35), (H(5, 30), 1.0), (H(7, 30), 1.0), (H(9), 0.15), (H(13, 40), 0.15), (H(14, 20), 0.8), (H(16), 0.3), (H(18, 30), 0.0)],
    'shelf_lo': [(H(4, 30), 0.0), (H(5, 50), 0.0), (H(6, 20), 1.0), (H(11), 0.85), (H(15), 0.5), (H(17, 30), 0.15), (H(18, 30), 0.0)],
    'shelf_hi': [(H(4, 30), 0.0), (H(6, 20), 0.0), (H(6, 50), 1.0), (H(12), 0.7), (H(16), 0.3), (H(18), 0.0)],
    'case0':    [(H(4, 30), 0.0), (H(5, 40), 0.0), (H(6, 10), 1.0), (H(8, 30), 0.65), (H(9), 1.0), (H(13), 0.55), (H(17), 0.2), (H(18, 15), 0.0)],
    'case1':    [(H(4, 30), 0.0), (H(6, 30), 0.0), (H(7), 1.0), (H(12), 0.6), (H(14, 30), 0.6), (H(15), 1.0), (H(17, 30), 0.3), (H(18, 20), 0.0)],
    'case2':    [(H(4, 30), 0.0), (H(6, 10), 0.0), (H(6, 40), 1.0), (H(10), 0.6), (H(14), 0.3), (H(16), 0.1), (H(17), 0.0)],
}
GROUPS = list(FILL)
STEAM = [(H(4, 30), 1.0), (H(7, 20), 0.9), (H(8, 20), 0.0), (H(13, 30), 0.0), (H(14), 0.6), (H(14, 40), 0.0)]
TRAILS = [(H(4, 30), 1.0), (H(6, 10), 0.8), (H(6, 50), 0.0), (H(17, 20), 0.0), (H(18), 0.7), (H(18, 30), 1.0)]
GHOST = 0.8     # höchste Deckkraft eines Geistes
WINDOW = 12.0    # Belichtungsfenster in Minuten


def sun_dir(t):
    """Richtung zur Sonne und Bruchteil-Index zwischen den Pässen"""
    x = float(np.clip(np.interp(t, SUN_T, np.arange(len(SUNS))), 0, len(SUNS) - 1))
    i = min(int(x), len(SUNS) - 2)
    f = x - i
    az = math.radians(SUNS[i][0] * (1 - f) + SUNS[i + 1][0] * f)
    el = math.radians(SUNS[i][1] * (1 - f) + SUNS[i + 1][1] * f)
    return (math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)), x


def lights(t):
    return dict(sky=curve(t, SKY), lamps=curve(t, LAMPS) * LAMP_K, oven=curve(t, OVEN), street=curve(t, STREET),
                sun_w=curve(t, SUNW) * SUN_K, sun_c=curve(t, SUNC), expo=curve(t, EXPO))
