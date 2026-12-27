import datetime
from playwright.sync_api import sync_playwright
B='http://127.0.0.1:8765'
S={'cover':('/',None),
 'zuendfolge':('/vorschau/auto/zuendfolge/','Beispiel-Website für Kfz-Werkstätten'),
 'kamm':('/vorschau/friseur/studio-kamm/','Beispiel-Website für Friseursalons'),
 'ferreira':('/vorschau/cafe/cafe-ferreira/','Beispiel-Website für Cafés')}
with sync_playwright() as p:
    b=p.chromium.launch(args=['--use-gl=swiftshader','--enable-unsafe-swiftshader'])
    for n,(u,cap) in S.items():
        c=b.new_context(locale='de-DE',viewport={'width':1200,'height':900 if not cap else 836},device_scale_factor=1.6)
        g=c.new_page(); g.clock.set_fixed_time(datetime.datetime(2026,12,29,9,30))
        g.goto(B+u,wait_until='load'); g.wait_for_timeout(3500)
        if not cap: g.screenshot(path=n+'.jpg',type='jpeg',quality=94)
        else:
            g.screenshot(path=n+'-raw.png')
            open(n+'.html','w').write(f'''<meta charset="utf-8"><link rel="stylesheet" href="font.css"><body style="margin:0;width:1200px;height:900px;background:#0f1713;font-family:'Hanken Grotesk'"><img src="{n}-raw.png" style="display:block;width:1200px;height:836px"><div style="height:64px;padding:0 36px;display:flex;align-items:center;justify-content:space-between;font-size:25px;font-weight:500;color:#f3efe4"><span>{cap}</span><span style="color:#e3c88f">kravets-webdesign.de</span></div>''')
            c2=b.new_context(viewport={'width':1200,'height':900},device_scale_factor=1.6); h=c2.new_page()
            h.goto(f'file:///home/claude/gm/{n}.html'); h.wait_for_timeout(600); h.screenshot(path=n+'.jpg',type='jpeg',quality=94); c2.close()
        c.close()
    b.close()
