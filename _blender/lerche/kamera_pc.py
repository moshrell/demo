# Breitbild 16:9: dieselbe Fahrt wie KAM in film.py, mit engerem Winkel und mehr Abstand (sonst verzerrt der Rand). Ausdruck, film.py wertet ihn mit KAM aus.
# s = Abstand mal, k = Winkel mal; vor dem Abheben steht die Kapsel im rechten Drittel, links bleibt Himmel für den Titel
(lambda M, W, P: [(lambda T, x, y, z, w, p, f: (lambda s, k: (lambda X, Y, Z: (lambda ez, ew: (
    T, X, Y, Z,
    (ew + math.degrees(math.atan(k * math.tan(math.radians(w - ew)))) if s > 1.02 else w) + W.get(T, 0),
    (ez + math.degrees(math.atan(k * math.tan(math.radians(p - ez)))) if s > 1.02 else p) + P.get(T, 0),
    2 * math.degrees(math.atan(k * math.tan(math.radians(f) / 2)))))(
        math.degrees(math.atan2(-Z, math.hypot(X, Y))), math.degrees(math.atan2(-X, -Y))))(x * s, y * s, z * s if not 0 <= T <= .13 else z))(*M(T, abs(y))))(*q) for q in KAM])(
    lambda T, d: (lambda s: (s, .70 - .05 * min(1, max(0, (s - 1) / .5))))(
        1 + .5 * min(1, max(0, (d - 16) / 40)) if T < .3 else 1.18 if T > 8 else 1 + .5 * min(1, max(0, (d - 3.2) / 14)) if T < 2.99 or T > 6.1 else 1),
    {-1: -5, -.62: -7, -.28: -10, 0: -12, .13: -9, .27: -3}, {0: -3, 3.4: -3, 5.6: -3})
