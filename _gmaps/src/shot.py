import datetime
from playwright.sync_api import sync_playwright
P={'home':'/uk/../','zf':'/vorschau/auto/zuendfolge/','kamm':'/vorschau/friseur/studio-kamm/','sg':'/vorschau/auto/sechsgang/','cafe':'/vorschau/cafe/cafe-ferreira/'}
P['home']='/'
with sync_playwright() as p:
    b=p.chromium.launch(args=['--use-gl=swiftshader','--enable-unsafe-swiftshader'])
    for mode,kw in (('d',dict(viewport={'width':1280,'height':800},device_scale_factor=2)),('m',dict(viewport={'width':390,'height':780},device_scale_factor=3,is_mobile=True,has_touch=True))):
        c=b.new_context(locale='de-DE',**kw)
        for n,u in P.items():
            g=c.new_page(); g.clock.set_fixed_time(datetime.datetime(2026,12,29,9,30)); g.goto('http://127.0.0.1:8765'+u,wait_until='load'); g.wait_for_timeout(3500)
            g.screenshot(path=f'/home/claude/gm/{n}-{mode}.png'); g.close()
        c.close()
    b.close()
