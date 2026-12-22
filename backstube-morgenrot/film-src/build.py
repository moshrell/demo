"""Schneidet die echten Aufnahmen (Coverr) zu sechs+1 Szenen: ein Farbton, harte Schnitte, Ausschnitt je Bildschirm.
   python3 build.py <ordner mit 1080p-originalen> <zielordner> [szene …]     Quellen: README, Abschnitt „Film“."""
import subprocess, sys, os
src, out, only = sys.argv[1], sys.argv[2], sys.argv[3:]
# Licht: Backstube nachts, Laden tags, Kuchen am Nachmittag, Feierabend. Alles auf denselben warmen Ton.
NIGHT = "eq=gamma=1.22:saturation=1.06,colorbalance=rm=.03:bm=-.03"
OVEN  = "eq=gamma=.94:contrast=1.05:saturation=.86,colorbalance=rm=.015:bm=-.01"
DAY   = "eq=gamma=1.0:contrast=1.08:saturation=1.12,colorbalance=rs=.03:bs=-.04:rm=.08:gm=.015:bm=-.09:rh=.05:gh=.01:bh=-.08"
MAKRO = "eq=gamma=1.15:saturation=.7,colorbalance=rm=.05:gm=-.03:bm=-.02:rh=.03:gh=-.02:bh=-.02"   # unscharfe Kante schimmert sonst grün
CAKE  = "eq=gamma=1.14:contrast=1.08:saturation=1.05,colorbalance=rm=.03:bm=-.03"
DUSK  = "eq=gamma=.84:contrast=1.08:saturation=.85,colorbalance=rs=.02:rm=.10:gm=-.01:bm=-.06:rh=.09:gh=-.01:bh=-.07"
# (clip, von, dauer, x-mitte hochformat start→ende 0..1, licht)
SCENES = {
 "hero":        [("chef-making-bread", 0.0, 8.2, .50, .50, NIGHT)],
 "nacht":       [("cutting-bread-dough", 0.0, 3.8, .40, .40, MAKRO), ("preparing-homemade", 5.0, 5.0, .55, .60, NIGHT)],
 "oeffnung":    [("taking-bread-out", 4.0, 7.4, .42, .60, OVEN), ("cutting-homemade", 1.5, 4.5, .50, .50, NIGHT)],
 "fruehstueck": [("barista-gives", 0.2, 5.4, .35, .52, DAY), ("over-the-shoulder", 0.4, 3.8, .40, .45, DAY)],
 "mittag":      [("close-up-of-barista-taking", 0.0, 3.6, .46, .56, DAY), ("barista-adds", 1.0, 4.0, .55, .60, DAY)],
 "kuchen":      [("decorating-pie-with", 1.0, 3.6, .40, .40, CAKE), ("serving-pumpkin", 0.0, 4.2, .50, .60, CAKE), ("serving-pumpkin", 10.5, 4.0, .65, .60, CAKE)],
 "feierabend":  [("barista-sprays", 3.6, 7.0, .51, .42, DUSK)],
}
FMT = {"v": (810, 720, 960, 27), "h": (1920, 1600, 900, 27)}
for name, shots in SCENES.items():
    if only and name not in only: continue
    for f, (cw, w, h, crf) in FMT.items():
        cmd, fc = ["ffmpeg", "-y", "-loglevel", "error"], []
        for i, (c, a, d, x0, x1, look) in enumerate(shots):
            cmd += ["-ss", str(a), "-t", str(d), "-i", f"{src}/{c}.mp4"]
            u = f"min(t/{d},1)"; e = f"({u}*{u}*(3-2*{u}))"
            x = f"max(0,min(iw-ow,iw*({x0}+({x1}-{x0})*{e})-ow/2))" if cw < 1920 else "0"
            fc.append(f"[{i}:v]crop={cw}:1080:'{x}':0,scale={w}:{h}:flags=lanczos,hqdn3d=1.5:1.5:4:4,{look},fps=24,setsar=1,format=yuv420p[v{i}]")
        fc.append("".join(f"[v{i}]" for i in range(len(shots))) + f"concat=n={len(shots)}:v=1[o]")
        t = f"{out}/{name}-{f}"
        subprocess.run(cmd + ["-filter_complex", ";".join(fc), "-map", "[o]", "-an", "-c:v", "libx264", "-preset", "slow", "-crf", str(crf),
            "-profile:v", "high", "-pix_fmt", "yuv420p", "-g", "48", "-movflags", "+faststart", t + ".mp4"], check=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", t + ".mp4", "-frames:v", "1", "-c:v", "libwebp", "-quality", "80", t + ".webp"], check=True)
        print(name, f, os.path.getsize(t + ".mp4") // 1024, "KB")
