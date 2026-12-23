"""PNG-Bilder → alles, was die Seite lädt (lerche/public/film + lerche/src/data/film.json).
  python3 web.py auf=/tmp/D/auf film=/tmp/D/film [art=quer] [crf=23]      quer = Breitbild → public/film-pc, film-pc.json
film: 1218 Bilder mit dicht=4. Heraus kommen
  s/NN.h264  H.264 ohne B-Bilder, Schlüsselbild alle GOP Bilder, je SEG Bilder eine Datei; die Seite dekodiert mit WebCodecs, daher Bild für Bild unter dem Finger
  t/NNNN.webp jedes 4. Bild: Raster, solange der Strom lädt, und Ersatz für Browser ohne WebCodecs
  auf.mp4, auf.webp Vorspann und sein erstes Bild"""
import glob, json, math, os, shutil, subprocess, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image
A = dict(a.split('=', 1) for a in sys.argv[1:]); HERE = os.path.dirname(os.path.abspath(__file__)); L = HERE + '/../../lerche'; Q = A.get('art') == 'quer'; NAME = 'film-pc' if Q else 'film'; O = f'{L}/public/{NAME}'
D, GOP, SEG, BT = 4, 12, 60, ['-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709']
# Korn raus (frisst Datenrate), Kanten leicht nachziehen: das Bild wird auf dem Telefon vergrößert. aq-mode 3 gibt dunklen Flächen mehr ab.
VF = 'hqdn3d=1.6:1.2:0:0,unsharp=5:5:0.55:5:5:0,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p'
X = 'ref=3:aq-mode=3:aq-strength=0.9:deblock=-1,-1'
src = open(HERE + '/film.py').read(); ns = {'np': np, 'math': math}; exec(src[src.index('class Kurve'):src.index('#        T      x')], ns)
n, post = round(8.3 * 34 * D) + 1, 22 * D; B = [f"{A['film']}/{i:04d}.png" for i in range(n + post)]; assert all(map(os.path.exists, B)), [b for b in B if not os.path.exists(b)][:5]
def webp(p): im = Image.open(p[0]).convert('RGB'); im.resize((960, 540) if Q else (540, 960), Image.LANCZOS).save(p[1], quality=58, method=6)
if __name__ == '__main__':
    shutil.rmtree(O, True); os.makedirs(O + '/t'); os.makedirs(O + '/s'); q = subprocess.run(['ffmpeg', '-v', 'error', '-framerate', '60', '-i', A['film'] + '/%04d.png', '-vf', VF, '-c:v', 'libx264', '-preset', 'veryslow', '-crf', A.get('crf', '23'), '-profile:v', 'high', '-bf', '0', '-g', str(GOP), '-keyint_min', str(GOP), '-sc_threshold', '0', '-x264-params', 'aud=1:repeat-headers=1:zones=0,90,b=1.35:' + X, '-maxrate', '14M', '-bufsize', '5M', *BT, '-f', 'h264', '-'], check=True, capture_output=True).stdout
    # Zugriffseinheiten: jede beginnt mit AUD (NAL-Typ 9)
    st = []; i = q.find(b'\0\0\0\1\x09')
    while i >= 0: st.append(i); i = q.find(b'\0\0\0\1\x09', i + 4)
    st.append(len(q)); gr = [b - a for a, b in zip(st, st[1:])]; assert len(gr) == len(B), (len(gr), len(B))
    for k in range(0, len(B), SEG): open(f'{O}/s/{k // SEG:02d}.h264', 'wb').write(q[st[k]:st[min(k + SEG, len(B))]])
    sps = q.find(b'\0\0\0\1\x67') + 5; codec = 'avc1.' + q[sps:sps + 3].hex()
    with ProcessPoolExecutor() as e: list(e.map(webp, [(B[k], f'{O}/t/{k // D:04d}.webp') for k in range(0, len(B), D)]))
    T = '/tmp/web_auf'; shutil.rmtree(T, True); os.makedirs(T); a = sorted(glob.glob(A['auf'] + '/0*.png'))
    for k, p in enumerate(a + [B[0]]): os.symlink(os.path.abspath(p), f'{T}/{k:04d}.png')       # endet auf Bild 0 des Films
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', '24', '-i', T + '/%04d.png', '-vf', VF, '-c:v', 'libx264', '-preset', 'veryslow', '-crf', '23' if Q else '20', '-x264-params', X, *BT, '-movflags', '+faststart', '-an', O + '/auf.mp4'], check=True)
    Image.open(a[0]).convert('RGB').save(O + '/auf.webp', quality=82)
    json.dump(dict(w=Image.open(B[0]).width, h=Image.open(B[0]).height, at=[0, 1.1, 3.4, 4.5, 5.6, 7.3, 8.3], end=8.3, fps=34 * D, n=n, post=post, dicht=D, gop=GOP, seg=SEG, codec=codec, gr=gr, altFps=34, alt=[round(ns['ALT'](k / 34)) for k in range(283)]), open(L + f'/src/data/{NAME}.json', 'w'), separators=(',', ':'))
    mb = lambda d: sum(os.path.getsize(f) for f in glob.glob(O + d)) / 1e6; print(codec, f"Strom {mb('/s/*'):.1f} MB, Raster {mb('/t/*'):.1f} MB, Vorspann {mb('/auf.*'):.2f} MB, größtes Teil {max(map(os.path.getsize, glob.glob(O + '/s/*'))) / 1e3:.0f} kB")
