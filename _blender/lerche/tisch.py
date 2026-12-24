# Frühstück auf dem Tisch (von aerostat.py ausgeführt). Kamera schaut nach +y (Kabine ist mit dreh gedreht: hier zählt der Kabinenwinkel).
def pol(w, r): a = rad(w); return r * math.sin(a), r * math.cos(a)
B = 276                                                      # Blickrichtung der Kamera im Kabinenwinkel
setz(tee, ('teapot',), *pol(B + 40, .13), rad(30), 1.25)
setz(tee, ('sugar',), *pol(B - 150, .20), 0, 1.1)
for w, r, k in ((B - 48, .36, 0), (B + 62, .39, 1), (B + 175, .40, 0), (B - 118, .41, 1)):
    x, y = pol(w, r); setz(tee, ('saucer_circular_04' if k else 'saucer_circular_03',), x, y, 0, 1.12); setz(tee, ('cup_small_01' if k else 'cup_small_02',), x, y, rad(-w + 40), 1.1, TZ + .012)
    tasse = fk.material('Tee', (.13, .045, .012), .05); dreh('Tee', [(0, 0), (.036, 0)], tasse).location = (x, y, TZ + .062)
x, y = pol(B + 5, .30); setz(tee, ('plate_large_circular_03',), x, y, 0, 1.25)
for i, (dx, dy, z, rz, sc_) in enumerate(((-.035, 0, .02, 20, 1), (.04, .02, .02, 75, .95), (0, -.01, .062, 130, .98))): setz(cr, (), x + dx, y + dy, rad(rz), sc_ * .82, TZ + z)
# Glas mit Orangensaft
SAFT = fk.material('Saft', (.95, .42, .04), .12, Subsurface_Weight=.4)
for w, r in ((B - 14, .47), (B + 34, .46)):
    x, y = pol(w, r); dreh('Glas', [(.030, .0), (.034, .115), (.0325, .115), (.0285, .006), (0, .006)], TRINKGLAS).location = (x, y, TZ + .004); dreh('Saft', [(0, .007), (.028, .007), (.031, .078), (0, .078)], SAFT).location = (x, y, TZ + .004)
