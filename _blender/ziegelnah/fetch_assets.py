"""Himmel von Poly Haven (CC0) nach ./assets"""
import json, os, subprocess
H = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets'); os.makedirs(H, exist_ok=True)
c = ['curl', '-sSfL', '--retry', '4', '-A', 'Mozilla/5.0']
for n in ('farm_field_puresky', 'kloppenheim_06', 'evening_road_01_puresky'):
    p = f'{H}/{n}.hdr'
    if os.path.exists(p): continue
    j = json.loads(subprocess.run(c + [f'https://api.polyhaven.com/files/{n}'], check=True, capture_output=True).stdout)
    subprocess.run(c + ['-o', p, j['hdri']['4k']['hdr']['url']], check=True)
