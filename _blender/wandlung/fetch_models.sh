#!/bin/sh
# Lädt die CC0-Möbelmodelle von Poly Haven (glTF 1k) nach ./assets/models/<name>/ für den Zustand live=1 («Einziehen»)
D="${1:-$(dirname "$0")/assets}/models"; mkdir -p "$D"
for n in sofa_03 mid_century_lounge_chair modern_coffee_table_01 pachira_aquatica_01 potted_plant_02 side_table_01 throw_pillows_01 hanging_picture_frame_02 ceramic_vase_02 vintage_cabinet_01 Rockingchair_01 cardboard_box_01 wooden_ladder_02 wall_clock; do
  [ -f "$D/$n/$n.gltf" ] && continue
  mkdir -p "$D/$n"
  curl -s https://api.polyhaven.com/files/$n | python3 -c "
import json,sys
g=json.load(sys.stdin)['gltf']['1k']['gltf']
print(g['url'], '$n.gltf')
for p,v in g['include'].items(): print(v['url'], p)
" | while read u p; do mkdir -p "$D/$n/$(dirname "$p")"; curl -s -o "$D/$n/$p" "$u"; done
done
ls "$D"
