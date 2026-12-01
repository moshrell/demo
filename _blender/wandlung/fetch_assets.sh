#!/bin/sh
# Lädt die CC0-Texturen/HDRI von Poly Haven in ./assets (1k JPG, HDRI 2k)
D="${1:-$(dirname "$0")/assets}"; mkdir -p "$D"
for n in old_linoleum_flooring_01 decrepit_wallpaper oak_wood_planks white_plaster_02 laminate_floor_02 painted_plaster_wall dirty_carpet beige_wall_001 herringbone_parquet old_wood_floor worn_plaster_wall wool_boucle rough_linen; do
  j=$(curl -s https://api.polyhaven.com/files/$n)
  for m in Diffuse:diff nor_gl:nor Rough:rough; do
    k=${m%%:*}; s=${m##*:}
    u=$(printf '%s' "$j" | python3 -c "import json,sys;f=json.load(sys.stdin);print(f.get('$k',{}).get('1k',{}).get('jpg',{}).get('url',''))")
    [ -n "$u" ] && [ ! -f "$D/${n}_$s.jpg" ] && curl -s -o "$D/${n}_$s.jpg" "$u"
  done
done
u=$(curl -s https://api.polyhaven.com/files/eilenriede_park | python3 -c "import json,sys;print(json.load(sys.stdin)['hdri']['2k']['hdr']['url'])")
[ -f "$D/sky.hdr" ] || curl -s -o "$D/sky.hdr" "$u"
ls "$D" | wc -l
