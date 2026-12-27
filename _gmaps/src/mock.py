from playwright.sync_api import sync_playwright
def phone(img,w,bar,fg,extra=''):
    s=w/390
    return f'''<div class="ph" style="width:{w+22}px;{extra}"><div class="scr" style="background:{bar}">
<div style="height:{47*s}px;position:relative;color:{fg};font:600 {15*s}px sans-serif"><span style="position:absolute;left:{30*s}px;top:{15*s}px">9:41</span><i style="position:absolute;left:50%;top:{10*s}px;width:{112*s}px;height:{31*s}px;margin-left:{-56*s}px;background:#000;border-radius:40px"></i><b style="position:absolute;right:{28*s}px;top:{18*s}px;width:{24*s}px;height:{11*s}px;border-radius:{3*s}px;background:{fg}"></b></div>
<img src="{img}" style="width:{w}px;display:block"></div></div>'''
CSS='''<style>*{margin:0;padding:0;box-sizing:border-box}body{width:960px;height:720px;overflow:hidden;position:relative;font-family:'Hanken Grotesk',sans-serif}
.ph{position:absolute;padding:11px;background:#0b0b0d;border-radius:52px;box-shadow:0 0 0 2px #4a4a50,0 30px 60px rgba(0,0,0,.45)}.scr{border-radius:42px;overflow:hidden}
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
    for n,h in (('cover',cover),('handys',phones)):
        open(n+'.html','w').write('<meta charset="utf-8"><link rel="stylesheet" href="font.css">'+h)
        g.goto('file:///home/claude/gm/'+n+'.html'); g.wait_for_timeout(800); g.screenshot(path=n+'.jpg',type='jpeg',quality=93)
    b.close()
