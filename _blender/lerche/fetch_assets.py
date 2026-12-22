"""Möbel, Geschirr, Gras, Texturen von Poly Haven (CC0) nach ./assets. python3 fetch_assets.py"""
import json, os, subprocess
H = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets'); os.makedirs(H, exist_ok=True)
def curl(u, p=None):
    c = ['curl', '-sSfL', '--retry', '6', '--retry-all-errors', '-A', 'Mozilla/5.0', u]
    if p:
        if os.path.exists(p) and os.path.getsize(p): return
        os.makedirs(os.path.dirname(p), exist_ok=True); subprocess.run(c + ['-o', p], check=True)
    else: return json.loads(subprocess.run(c, check=True, capture_output=True).stdout)
f = lambda a: curl(f'https://api.polyhaven.com/files/{a}')
for m, r in (('mid_century_lounge_chair', '2k'), ('tea_set_01', '1k'), ('croissant', '1k'), ('food_pears_asian_01', '1k'), ('brass_vase_04', '1k'), ('binoculars', '1k'), ('throw_pillows_01', '1k'), ('grass_medium_01', '1k'), ('fir_sapling_medium', '1k')):
    g = f(m)['gltf'][r]['gltf']; curl(g['url'], f'{H}/{m}/{m}.gltf')
    for k, v in g['include'].items(): curl(v['url'], f'{H}/{m}/{k}')
for t, r in (('herringbone_parquet', '2k'), ('fabric_pattern_07', '1k'), ('grass_ground', '2k')):
    d = f(t)
    for k, n in (('Diffuse', 'diff'), ('nor_gl', 'nor'), ('Rough', 'rough')):
        if k in d: curl(d[k][r]['jpg']['url'], f'{H}/{t}_{n}.jpg')
