# Полноэкранные пролёты из кадров Treppauf: начало (0..140) и финал (318..400)
import subprocess,cv2
D='/home/claude/demo/treppauf/public/fly/tel/%04d.webp'
def e(x): return 4*x**3 if x<.5 else 1-(-2*x+2)**3/2
def mk(out,fn,n):
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1080x2216','-r','30','-i','-','-c:v','libx264','-crf','12','-preset','veryfast','-g','15','-pix_fmt','yuv420p',out],stdin=subprocess.PIPE)
    for i in range(n):
        im=cv2.imread(D%round(fn(i/30)))[:,48:672]
        im=cv2.resize(im,(1080,2216),interpolation=cv2.INTER_LANCZOS4)
        im=cv2.addWeighted(im,1.35,cv2.GaussianBlur(im,(0,0),2),-.35,0); p.stdin.write(im.tobytes())
    p.stdin.close(); assert p.wait()==0
mk('assets/film.mp4',lambda t: t/2.7*128 if t<2.7 else 128+12*e(min(1,(t-2.7)/.6)),105)
mk('assets/finale.mp4',lambda t: 318+82*(1-(1-min(1,t/2.5))**1.6),90)
