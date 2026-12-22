"""Modelle, Texturen, Himmel von Poly Haven (CC0) nach ./assets. python3 fetch_assets.py"""
import json, os, subprocess
H = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets'); os.makedirs(H, exist_ok=True)
def curl(u, p=None):
    c = ['curl', '-sSfL', '--retry', '4', '-A', 'Mozilla/5.0', u]
    if p:
        if os.path.exists(p) and os.path.getsize(p): return
        os.makedirs(os.path.dirname(p), exist_ok=True); subprocess.run(c + ['-o', p], check=True)
    else: return json.loads(subprocess.run(c, check=True, capture_output=True).stdout)
f = lambda a: curl(f'https://api.polyhaven.com/files/{a}')
for m in ('island_tree_01', 'fir_sapling_medium', 'searsia_burchellii', 'grass_medium_01'):
    g = f(m)['gltf']['1k']['gltf']
    curl(g['url'], f'{H}/{m}/{m}.gltf')
    for k, v in g['include'].items(): curl(v['url'], f'{H}/{m}/{k}')
for t, r in (('red_brick', '2k'), ('grass_ground', '2k'), ('asphalt_02', '2k'), ('gravel_floor_02', '1k')):
    d = f(t)
    for k, n in (('Diffuse', 'diff'), ('nor_gl', 'nor'), ('Rough', 'rough')):
        if k in d: curl(d[k][r]['jpg']['url'], f'{H}/{t}_{n}.jpg')
curl(f('kloofendal_28d_misty_puresky')['hdri']['2k']['hdr']['url'], f'{H}/himmel.hdr')
curl(f('kloofendal_48d_partly_cloudy_puresky')['hdri']['4k']['hdr']['url'], f'{H}/wolken.hdr')
