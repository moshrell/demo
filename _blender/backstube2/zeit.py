"""Bild -> Uhrzeit (Minuten). Dichter, wo viel passiert. Die Tabelle geht als zeit.json an die Seite."""
import json
H = lambda h, m=0: h * 60 + m
N = 180
KEYS = [(0, H(4, 30)), (40, H(5, 50)), (62, H(6, 36)), (70, H(7, 14)), (88, H(8)), (96, H(10, 4)), (100, H(10, 30)), (116, H(11, 0)), (120, H(13, 34)), (128, H(14, 2)), (144, H(15)), (150, H(17)), (156, H(17, 24)), (174, H(18, 10)), (179, H(18, 30))]


def ease(t): t = min(1.0, max(0.0, t)); return t * t * (3 - 2 * t)


def curve(t, keys):
    if t <= keys[0][0]: return keys[0][1]
    for (a, x), (b, y) in zip(keys, keys[1:]):
        if t <= b:
            f = (t - a) / (b - a)
            return tuple(p + (q - p) * f for p, q in zip(x, y)) if isinstance(x, tuple) else x + (y - x) * f
    return keys[-1][1]


def minute(f): return curve(f, KEYS)


if __name__ == '__main__': print(json.dumps([round(minute(f), 1) for f in range(N)]))
