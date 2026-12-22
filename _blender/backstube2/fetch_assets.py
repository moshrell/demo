"""Сканы и текстуры (всё CC0) -> ./assets. ambientCG: 13 булочек/хлебов, срезы хлеба и сыра. Poly Haven: круассан, торты, чашки, доска, текстуры.
python3 fetch_assets.py   (в облаке и на серверах GitHub: ключ vorher=python3 fetch_assets.py)"""
import json, os, subprocess, sys, urllib.request, zipfile
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets')
UA = 'kravets-demo'


def cu(u, o):
    if os.path.exists(o) and os.path.getsize(o) > 0: return
    os.makedirs(os.path.dirname(o), exist_ok=True)
    subprocess.run(['curl', '-fsSL', '--retry', '12', '--retry-delay', '10', '--retry-all-errors', '--connect-timeout', '12', '-m', '180', '-A', UA, '-o', o, u], check=True)


def g(u): return json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': UA}), timeout=60).read())


for n in [f'3DBread{i:03d}_SQ-1K-JPG' for i in range(1, 13)] + ['3DBread013_LQ-2K-JPG', 'FoodCrossSectionSet004_1K-JPG', 'FoodCrossSectionSet005_1K-JPG']:
    d = f'{A}/bread/{n.split("_")[0]}'
    if os.path.isdir(d): continue
    cu(f'https://ambientcg.com/get?file={n}.zip', f'{A}/{n}.zip')
    zipfile.ZipFile(f'{A}/{n}.zip').extractall(d); os.remove(f'{A}/{n}.zip')
for n in 'croissant carrot_cake strawberry_chocolate_cake tea_set_01 wooden_cutting_board wooden_bowl_01'.split():
    f = g(f'https://api.polyhaven.com/files/{n}')['gltf']['1k']['gltf']
    cu(f['url'], f'{A}/ph/{n}/{n}.gltf')
    for p, v in f['include'].items(): cu(v['url'], f'{A}/ph/{n}/{p}')
for n in 'oak_veneer_01 wood_table_worn rough_linen white_plaster_rough_01 red_brick_03'.split():
    f = g(f'https://api.polyhaven.com/files/{n}')
    for m, s in (('Diffuse', 'diff'), ('nor_gl', 'nor'), ('Rough', 'rough')): cu(f[m]['2k']['jpg']['url'], f'{A}/tex/{n}_{s}.jpg')
print('assets ok')
