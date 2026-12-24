"""Сверка рендера с фото.  Нужны opencv-python-headless, numpy.
python3 foto.py kamera <фото> <punkte.json>     поставить камеру Blender туда, где стоял фотограф
    punkte.json: [[X, Y, Z, x, y], ...] = точка сцены в метрах и её пиксель на фото; от 6 точек, не все в одной плоскости
python3 foto.py lupe <фото> x0,y0,x1,y1 [aus.jpg]     увеличить кусок фото (доли 0..1) с сеткой пикселей, чтобы снять координаты
python3 foto.py vergleich <фото> <рендер> [aus.jpg] [box=x0,y0,x1,y1]     лист: фото, рендер, контуры фото поверх рендера, то же серым
    box = сравнить только этот кусок кадра (доли 0..1), чтобы рассмотреть деталь"""
import json, math, sys
import cv2
import numpy as np


def load(p):
    a = cv2.imread(p)                               # поворот из EXIF учитывается
    if a is None:
        raise SystemExit(f'не читается: {p}')
    return a


def kamera(foto, punkte):
    h, w = load(foto).shape[:2]
    P = np.array(json.load(open(punkte)), dtype=np.float64)
    if len(P) < 6:
        raise SystemExit('нужно от 6 точек')
    X, U = P[:, :3].copy(), P[:, 3:5].copy()      # OpenCV нужен сплошной массив
    if np.linalg.svd(X - X.mean(0))[1][2] < 0.02 * np.linalg.svd(X - X.mean(0))[1][0]:
        raise SystemExit('точки почти в одной плоскости: добавь точки другой глубины (боковая стена, крыша, пристройка)')

    def versuch(lens):
        f = lens / 36 * max(w, h)
        K = np.array([[f, 0, w / 2], [0, f, h / 2], [0, 0, 1]])
        ok, r, t = cv2.solvePnP(X, U, K, None, flags=cv2.SOLVEPNP_SQPNP)
        if not ok:
            return 1e9, None
        r, t = cv2.solvePnPRefineLM(X, U, K, None, r, t)
        q = cv2.projectPoints(X, r, t, K, None)[0][:, 0]
        return float(np.sqrt(((q - U) ** 2).sum(1).mean())), (r, t, q)

    c = np.geomspace(10, 400, 90)
    for _ in range(4):
        i = int(np.argmin([versuch(l)[0] for l in c]))
        lens = c[i]
        c = np.linspace(c[max(0, i - 1)], c[min(len(c) - 1, i + 1)], 40)
    err, res = versuch(lens)
    if res is None:
        raise SystemExit('камера не нашлась: проверь порядок и знаки координат')
    r, t, q = res
    R = cv2.Rodrigues(r)[0]
    loc = (-R.T @ t).ravel()
    M = R.T @ np.diag([1, -1, -1])                  # ось OpenCV -> ось Blender
    eul = (math.atan2(M[2, 1], M[2, 2]), math.asin(max(-1, min(1, -M[2, 0]))), math.atan2(M[1, 0], M[0, 0]))
    print(f'ошибка {err:.1f} пикс. = {err / max(w, h) * 100:.2f} % кадра', '(хорошо)' if err / max(w, h) < .01 else '-> ПЛОХО: неверная точка, размер здания или обрезанное фото')
    for p, a in zip(P, np.linalg.norm(q - U, axis=1)):
        print(f'  {p[:3].tolist()} мимо на {a:.1f} пикс.')
    print(f"cam.location = {tuple(round(float(v), 3) for v in loc)}\ncam.rotation_mode = 'XYZ'; cam.rotation_euler = {tuple(round(v, 5) for v in eul)}")
    print(f"cam.data.sensor_width = 36; cam.data.sensor_fit = 'AUTO'; cam.data.lens = {lens:.2f}; cam.data.shift_x = cam.data.shift_y = 0")
    print(f'рендер в пропорции фото: {w}x{h}')


def lupe(foto, box, aus='/tmp/lupe.jpg'):
    a = load(foto)
    h, w = a.shape[:2]
    x0, y0, x1, y1 = [round(float(v) * s) for v, s in zip(box.split(','), (w, h, w, h))]
    k = 1400 / max(x1 - x0, y1 - y0)
    b = cv2.resize(a[y0:y1, x0:x1], None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)
    st = max(1, round(max(x1 - x0, y1 - y0) / 10))
    for v in range(-(-x0 // st) * st, x1, st):
        cv2.line(b, (int((v - x0) * k), 0), (int((v - x0) * k), b.shape[0]), (255, 255, 0), 1)
        cv2.putText(b, str(v), (int((v - x0) * k) + 3, 16), 0, .5, (0, 255, 255), 1, cv2.LINE_AA)
    for v in range(-(-y0 // st) * st, y1, st):
        cv2.line(b, (0, int((v - y0) * k)), (b.shape[1], int((v - y0) * k)), (255, 255, 0), 1)
        cv2.putText(b, str(v), (3, int((v - y0) * k) - 4), 0, .5, (0, 255, 255), 1, cv2.LINE_AA)
    cv2.imwrite(aus, b)
    print('лупа:', aus)


def vergleich(foto, rend, *rest):
    aus = next((a for a in rest if '=' not in a), '/tmp/vergleich.jpg')
    box = next((a[4:] for a in rest if a.startswith('box=')), '0,0,1,1')
    f, r = load(foto), load(rend)
    if abs(f.shape[1] / f.shape[0] - r.shape[1] / r.shape[0]) > .02:
        raise SystemExit(f'разные пропорции: фото {f.shape[1]}x{f.shape[0]}, рендер {r.shape[1]}x{r.shape[0]}')

    def teil(a):
        h, w = a.shape[:2]
        x0, y0, x1, y1 = [round(float(v) * s) for v, s in zip(box.split(','), (w, h, w, h))]
        return a[y0:y1, x0:x1]
    f, r = teil(f), teil(r)
    k = 900 / max(f.shape[:2])
    g = (round(f.shape[1] * k), round(f.shape[0] * k))
    f, r = (cv2.resize(a, g, interpolation=cv2.INTER_AREA) for a in (f, r))
    grau = [cv2.cvtColor(a, cv2.COLOR_BGR2GRAY) for a in (f, r)]
    weich = cv2.bilateralFilter(f, 9, 40, 5)         # порог по самому фото: видно и бледный край на бледном небе
    dx, dy = (np.take_along_axis(d, np.abs(d).argmax(2)[..., None], 2)[..., 0] for d in (cv2.Sobel(weich, cv2.CV_16S, *o) for o in ((1, 0), (0, 1))))
    st = np.abs(dx.astype(np.float32)) + np.abs(dy)
    hoch = float(np.clip(np.percentile(st, 95), 24, 200))
    kante = cv2.Canny(dx, dy, .4 * hoch, hoch)
    _, lab, stat, _ = cv2.connectedComponentsWithStats(kante, connectivity=8)
    kante[np.maximum(stat[:, 2], stat[:, 3])[lab] < 25] = 0        # листва и кирпич: короткие штрихи убрать
    kante = cv2.dilate(kante, np.ones((2, 2), np.uint8))
    lage = cv2.convertScaleAbs(r, alpha=.75)
    lage[kante > 0] = (0, 255, 255)
    oben = np.hstack([f, r])
    unten = np.hstack([lage, np.vstack([cv2.cvtColor(cv2.resize(np.hstack(grau), (g[0], g[1] // 2)), cv2.COLOR_GRAY2BGR),
                                       np.zeros((g[1] - g[1] // 2, g[0], 3), np.uint8)])])
    p = g[1] // 2                                   # снизу справа: цвета фото и рендера
    for i, a in enumerate((f, r)):
        d = np.float32(cv2.resize(a, (120, 120), interpolation=cv2.INTER_AREA).reshape(-1, 3))
        cv2.setRNGSeed(1)
        _, l, c = cv2.kmeans(d, 6, None, (3, 20, 1.0), 2, cv2.KMEANS_PP_CENTERS)
        n = np.bincount(l.ravel(), minlength=6)
        o = np.argsort(-n)
        print('фото  ' if i == 0 else 'рендер', f'яркость {grau[i].mean():.0f}/255, тёмные 5 % {np.percentile(grau[i], 5):.0f}, светлые 5 % {np.percentile(grau[i], 95):.0f}; цвета',
              ' '.join('#%02x%02x%02x %d%%' % (*[int(v) for v in c[j][::-1]], round(n[j] / 144)) for j in o))
        x, hh = g[0], (g[1] - p) // 2
        for j in o:
            b = int(g[0] * n[j] / n.sum())
            unten[p + i * hh:p + (i + 1) * hh - 4, x:x + b] = c[j]
            x += b
    cv2.imwrite(aus, np.vstack([oben, unten]), [1, 88])
    print('лист:', aus, '| сверху фото и рендер, снизу контуры фото поверх рендера, серое и цвета (верхняя полоса фото, нижняя рендер)')


if __name__ == '__main__':
    b = {'kamera': kamera, 'lupe': lupe, 'vergleich': vergleich}
    if len(sys.argv) < 4 or sys.argv[1] not in b:
        raise SystemExit(__doc__)
    b[sys.argv[1]](*sys.argv[2:])
