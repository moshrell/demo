from playwright.sync_api import sync_playwright
def phone(img,w,bar,fg,extra=''):
    s=w/390
    btn=lambda side,t,h:f'<u style="position:absolute;{side}:-3px;top:{t*s}px;width:3px;height:{h*s}px;background:#6b6c70;border-radius:{"2px 0 0 2px" if side=="left" else "0 2px 2px 0"}"></u>'
    R=47*s; bz=9*s; fr=4*s
    icons=f'<svg viewBox="0 0 78 14" style="position:absolute;right:{24*s}px;top:{19*s}px;width:{74*s}px" fill="{fg}"><rect x="0" y="8" width="3" height="5" rx="1"/><rect x="5" y="6" width="3" height="7" rx="1"/><rect x="10" y="3" width="3" height="10" rx="1"/><rect x="15" y="0" width="3" height="13" rx="1"/><path d="M33 13l-3-3.2a4.4 4.4 0 0 1 6 0zM27.6 7.4a8 8 0 0 1 10.8 0l-1.5 1.6a5.8 5.8 0 0 0-7.8 0zM25 4.6a11.8 11.8 0 0 1 16 0l-1.5 1.6a9.6 9.6 0 0 0-13 0z"/><rect x="48.5" y=".5" width="24" height="12" rx="3.6" fill="none" stroke="{fg}" opacity=".45"/><rect x="50" y="2" width="21" height="9" rx="2.3"/><rect x="74" y="4.5" width="1.6" height="4" rx=".8" opacity=".5"/></svg>'
    return f'''<div class="ph" style="width:{w+2*(bz+fr)}px;padding:{fr}px;border-radius:{R+bz+fr}px;{extra}">{btn("left",150,32)}{btn("left",210,60)}{btn("left",285,60)}{btn("right",230,95)}<div style="background:#050506;padding:{bz}px;border-radius:{R+bz}px"><div style="background:{bar};border-radius:{R}px;overflow:hidden">
<div style="height:{50*s}px;position:relative;color:{fg};font:600 {16*s}px 'Hanken Grotesk'"><span style="position:absolute;left:{36*s}px;top:{16*s}px">9:41</span><i style="position:absolute;left:50%;top:{11*s}px;width:{108*s}px;height:{31*s}px;margin-left:{-54*s}px;background:#000;border-radius:40px"></i>{icons}</div>
<img src="{img}" style="width:{w}px;display:block"></div></div></div>'''
CSS='''<style>*{margin:0;padding:0;box-sizing:border-box}body{width:960px;height:720px;overflow:hidden;position:relative;font-family:'Hanken Grotesk',sans-serif}
.ph{position:absolute;background:linear-gradient(100deg,#a3a4a8,#55565a 12%,#77787c 50%,#4a4b4f 88%,#97989c);box-shadow:0 26px 50px rgba(0,0,0,.5)}
h1{position:absolute;left:0;right:0;text-align:center;font-size:40px;font-weight:600;letter-spacing:-.01em}p{position:absolute;left:0;right:0;text-align:center;font-size:21px}</style>'''
HOME='#0f1713'
cover=CSS+f'''<body style="background:radial-gradient(120% 90% at 50% 15%,#f3ead8,#d9c49a)">
<div style="position:absolute;left:52px;top:128px;width:724px;background:#0b0b0d;border-radius:22px 22px 0 0;padding:14px;box-shadow:0 30px 60px rgba(40,25,0,.35)"><img src="home-d.png" style="width:696px;display:block;border-radius:6px"></div>
<div style="position:absolute;left:10px;top:591px;width:808px;height:22px;border-radius:2px 2px 18px 18px;background:linear-gradient(#d4d5d8,#8d8f95);box-shadow:0 18px 30px rgba(40,25,0,.3)"></div>
{phone("home-m.png",200,HOME,"#fff","left:700px;top:185px")}
<h1 style="top:42px;color:#161d18">Webdesign aus Gehrden</h1><p style="top:650px;color:#2c2415;font-weight:600">kravets-webdesign.de</p></body>'''
phones=CSS+f'''<body style="background:radial-gradient(110% 100% at 50% 0,#26332b,#0d1310)">
<h1 style="top:36px;color:#f3efe4">Auch auf dem Handy richtig gut</h1>
{phone("zf-m.png",240,"#0b1320","#fff","left:50px;top:134px")}
{phone("kamm-m.png",240,"#14160f","#fff","left:350px;top:114px")}
{phone("cafe-m.png",240,"#f4f6f9","#111","left:650px;top:134px")}
<p style="top:682px;color:#d9bd82">Beispiel-Websites · kravets-webdesign.de</p></body>'''
with sync_playwright() as p:
    b=p.chromium.launch(); g=b.new_page(viewport={'width':960,'height':720},device_scale_factor=2)
    for n,h in (('handys',phones),):
        open(n+'.html','w').write('<meta charset="utf-8"><link rel="stylesheet" href="font.css">'+h)
        g.goto('file:///home/claude/gm/'+n+'.html'); g.wait_for_timeout(800); g.screenshot(path=n+'.jpg',type='jpeg',quality=93)
    b.close()
