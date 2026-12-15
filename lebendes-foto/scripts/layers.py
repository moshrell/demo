"""Слои для «живого фото» из картинок Gemini.

Вход (quellen/): szene.jpg (весь кадр), hinten.jpg (тот же кадр без прилавка и корзины),
vorne-gemini.jpg (только корзина на пурпурном #FF00FF).
Выход (public/img/): l0-hinten.webp, l1-theke.webp (RGBA), l2-vorne.webp (RGBA).

Прилавок не берётся из theke-gemini.jpg: Gemini его перерисовал (короче, с ножками).
Его маска = где szene заметно отличается от hinten, минус корзина. Пиксели берутся из szene.
Под корзиной у прилавка дыра: её закрашивает inpaint, чтобы при сдвиге корзины не было пустоты.
Запуск: python3 scripts/layers.py (из папки проекта)
"""
import cv2
import numpy as np

S = 'quellen/'   # исходники из Gemini (на сайт не попадают)
D = 'public/img/'
sz = cv2.imread(S + 'szene.jpg')
hi = cv2.imread(S + 'hinten.jpg')
vo = cv2.imread(S + 'vorne-gemini.jpg')
assert sz.shape == hi.shape == vo.shape, 'картинки разного размера'

# 1. Корзина: всё, что не пурпурное. Пурпур в HSV: оттенок около 150 (из 180), высокая насыщенность.
hsv = cv2.cvtColor(vo, cv2.COLOR_BGR2HSV)
mag = cv2.inRange(hsv, (135, 120, 120), (165, 255, 255))
basket = cv2.bitwise_not(mag)
basket = cv2.morphologyEx(basket, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
basket = cv2.erode(basket, np.ones((3, 3), np.uint8))       # срезать пурпурную кайму
basket_soft = cv2.GaussianBlur(basket, (5, 5), 0)

# 2. Прилавок: разница szene и hinten.
diff = cv2.absdiff(cv2.GaussianBlur(sz, (5, 5), 0), cv2.GaussianBlur(hi, (5, 5), 0)).max(axis=2)
counter = (diff > 28).astype(np.uint8) * 255
counter = cv2.morphologyEx(counter, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
counter = cv2.morphologyEx(counter, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
# оставить только крупные куски (сам прилавок), мелкий шум убрать
n, lab, stats, _ = cv2.connectedComponentsWithStats(counter)
keep = np.zeros_like(counter)
for i in range(1, n):
    if stats[i, cv2.CC_STAT_AREA] > 20000:
        keep[lab == i] = 255
# дыры внутри прилавка (одинаковые по цвету места) залить
cnts, _ = cv2.findContours(keep, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
counter = np.zeros_like(keep)
cv2.drawContours(counter, cnts, -1, 255, -1)
# прилавок тянется до нижнего края кадра: в каждом столбце всё ниже первого пикселя прилавка — прилавок
cols = counter.any(axis=0)
first = np.argmax(counter > 0, axis=0)
for x in np.where(cols)[0]:
    counter[first[x]:, x] = 255
counter_all = cv2.bitwise_or(counter, basket)                # прилавок вместе с местом под корзиной
counter_soft = cv2.GaussianBlur(cv2.erode(counter_all, np.ones((3, 3), np.uint8)), (5, 5), 0)

# 3. Пиксели прилавка: из szene, под корзиной дорисовать (inpaint) по соседям прилавка.
theke_rgb = sz.copy()
hole = cv2.dilate(basket, np.ones((9, 9), np.uint8))
# Дыру заполняем деревом прилавка справа от корзины: в каждой строке копируем полосу правее дыры
# (со сдвигом, без зеркала: волокна дерева идут в ту же сторону), потом сглаживаем шов inpaint'ом. Так под корзиной видна та же столешница, а не размазня.
Hh, Ww = hole.shape
for y in range(Hh):
    xs = np.where(hole[y] > 0)[0]
    if not len(xs):
        continue
    x0, x1 = xs.min(), xs.max()
    w = x1 - x0 + 1
    m = 18  # отступ от края корзины: там остатки её обода
    src = theke_rgb[y, x1 + 1 + m:min(Ww, x1 + 1 + m + w)]
    if len(src) < 8:
        continue
    fill = np.resize(src, (w, 3)) if len(src) < w else src[:w]
    theke_rgb[y, x0:x1 + 1] = fill
seam = cv2.subtract(cv2.dilate(hole, np.ones((7, 7), np.uint8)), cv2.erode(hole, np.ones((7, 7), np.uint8)))
theke_rgb = cv2.inpaint(theke_rgb, seam, 5, cv2.INPAINT_TELEA)
theke_rgb[hole > 0] = cv2.GaussianBlur(theke_rgb, (3, 3), 0)[hole > 0]

# 4. Корзина: пиксели из szene (они точнее совпадают с кадром), где Gemini-слой показывает корзину.
vorne_rgb = sz.copy()


def save_rgba(rgb, alpha, name):
    rgba = cv2.cvtColor(rgb, cv2.COLOR_BGR2BGRA)
    rgba[:, :, 3] = alpha
    cv2.imwrite(D + name, rgba, [cv2.IMWRITE_WEBP_QUALITY, 86])


cv2.imwrite(D + 'l0-hinten.webp', hi, [cv2.IMWRITE_WEBP_QUALITY, 84])
save_rgba(theke_rgb, counter_soft, 'l1-theke.webp')
save_rgba(vorne_rgb, basket_soft, 'l2-vorne.webp')

# Контрольный лист: маски и сборка слоёв обратно (должна совпасть с szene).
comp = hi.astype(np.float32)
for rgb, a in ((theke_rgb, counter_soft), (vorne_rgb, basket_soft)):
    a = (a.astype(np.float32) / 255)[..., None]
    comp = comp * (1 - a) + rgb.astype(np.float32) * a
err = np.abs(comp - sz.astype(np.float32)).mean()
sheet = np.hstack([sz, cv2.cvtColor(counter_soft, cv2.COLOR_GRAY2BGR), cv2.cvtColor(basket_soft, cv2.COLOR_GRAY2BGR), comp.astype(np.uint8)])
cv2.imwrite('/tmp/lebendes-sheet.jpg', cv2.resize(sheet, None, fx=0.5, fy=0.5))
print('сборка обратно, средняя ошибка на пиксель:', round(float(err), 2))
print('площадь прилавка %:', round(counter.mean() / 2.55, 1), ' корзины %:', round(basket.mean() / 2.55, 1))
