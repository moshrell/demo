"""Schneidet die echten Aufnahmen (Coverr) zu einer Szene je Ware: ein Farbton, harte Schnitte, quadratischer Ausschnitt.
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
# (clip, von, dauer, x-mitte start→ende 0..1, licht); Ausschnitt quadratisch
SCENES = {
 "auftakt":     [("taking-bread-out", 7.2, 2.4, .50, .55, OVEN), ("decorating-pie-with", 1.0, 2.0, .42, .42, CAKE), ("barista-gives", 0.9, 2.2, .42, .46, DAY),
                 ("cutting-homemade", 1.5, 2.0, .50, .50, NIGHT), ("serving-pumpkin", 0.6, 2.4, .50, .54, CAKE)],
 "bauernbrot":  [("taking-bread-out", 5.6, 5.0, .45, .56, OVEN), ("cutting-homemade", 1.5, 4.5, .50, .50, NIGHT)],
 "sauerteig":   [("chef-making-bread", 0.0, 7.6, .50, .50, NIGHT), ("cutting-bread-dough", 0.0, 3.2, .42, .42, MAKRO), ("preparing-homemade", 5.0, 3.6, .55, .57, NIGHT)],
 "broetchen":   [("close-up-of-barista-taking", 0.0, 3.6, .42, .50, DAY)],
 "plunder":     [("over-the-shoulder", 0.4, 8.2, .42, .52, DAY)],
 "kaffee":      [("barista-gives", 0.2, 5.8, .40, .55, DAY)],
 "cappuccino":  [("barista-adds", 0.6, 7.0, .50, .54, DAY)],
 "kuerbis":     [("decorating-pie-with", 1.0, 3.6, .42, .42, CAKE), ("serving-pumpkin", 0.0, 4.2, .50, .58, CAKE), ("serving-pumpkin", 10.5, 4.0, .62, .60, CAKE)],
 "apfelkuchen": [("making-apple-pie", 3.6, 6.2, .50, .52, DAY)],
 "zwetschge":   [("making-a-plum-pie", 3.0, 6.8, .55, .58, DAY)],
}
FMT = {"": (1080, 960, 960, 27)}
for name, shots in SCENES.items():
    if only and name not in only: continue
    for f, (cw, w, h, crf) in FMT.items():
        cmd, fc = ["ffmpeg", "-y", "-loglevel", "error"], []
        for i, (c, a, d, x0, x1, look) in enumerate(shots):
            cmd += ["-ss", str(a), "-t", str(d), "-i", f"{src}/{c}.mp4"]
            u = f"min(t/{d},1)"; e = f"({u}*{u}*(3-2*{u}))"
            x = f"max(0,min(iw-ow,iw*({x0}+({x1}-{x0})*{e})-ow/2))" 
            fc.append(f"[{i}:v]crop={cw}:1080:'{x}':0,scale={w}:{h}:flags=lanczos,hqdn3d=1.5:1.5:4:4,{look},fps=24,setsar=1,format=yuv420p[v{i}]")
        fc.append("".join(f"[v{i}]" for i in range(len(shots))) + f"concat=n={len(shots)}:v=1[o]")
        t = f"{out}/{name}{f}"
        subprocess.run(cmd + ["-filter_complex", ";".join(fc), "-map", "[o]", "-an", "-c:v", "libx264", "-preset", "slow", "-crf", str(crf),
            "-profile:v", "high", "-pix_fmt", "yuv420p", "-g", "48", "-movflags", "+faststart", t + ".mp4"], check=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", t + ".mp4", "-frames:v", "1", "-c:v", "libwebp", "-quality", "80", t + ".webp"], check=True)
        print(name, f, os.path.getsize(t + ".mp4") // 1024, "KB")
