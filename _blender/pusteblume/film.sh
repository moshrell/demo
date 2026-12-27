#!/bin/bash
# Кадры -> петля: движение, 2,5 с тишины, 1,75 с появление нового цветка, около 1 с покоя. Зерно убирает кольца на градиенте.
#   bash film.sh <папка кадров 0000.png…> <ширина:высота> <выход без расширения>
# ПК: 17 кадров разбега (ab=-17 cam=quadrat, кадры 0-16) + 240 (cam=quadrat); телефон: 240 (cam=breit).
set -eu
n=$(ls "$1"/*.png | wc -l); off=$(python3 -c "print($n/24+2.5)")
ffmpeg -v error -y -framerate 24 -i "$1/%04d.png" -loop 1 -framerate 24 -t 2.8 -i "$1/0000.png" -filter_complex "[0]tpad=stop_mode=clone:stop_duration=4.25,format=yuv420p[a];[1]format=yuv420p[b];[a][b]xfade=duration=1.75:offset=$off,scale=$2:flags=lanczos,format=yuv420p,noise=c0s=5:c0f=u" -c:v libx264 -crf 23 -aq-mode 3 -preset slow -movflags +faststart -an "$3.mp4"
convert "$1/0000.png" -resize "${2/:/x}" -quality 82 -interlace Plane "$3.jpg"
