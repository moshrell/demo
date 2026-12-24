# Собственный звук ролика (синтез, прав третьих лиц нет). 120 BPM, склейки попадают в доли
import numpy as np,wave
R=48000;L=21;n=R*L;x=np.zeros((n,2));rg=np.random.default_rng(3)
def add(s,t,g=1,pan=0):
    i=int(t*R);s=s[:max(0,n-i)];x[i:i+len(s),0]+=s*g*(1-pan*.5);x[i:i+len(s),1]+=s*g*(1+pan*.5)
def T(d):return np.arange(int(d*R))/R
def lp(s,fc):
    S=np.fft.rfft(s);f=np.fft.rfftfreq(len(s),1/R);return np.fft.irfft(S/(1+(f/fc)**4),len(s))
def hp(s,fc):return s-lp(s,fc)
def kick():t=T(.32);return np.sin(2*np.pi*(48*t+9*(1-np.exp(-t*32))))*np.exp(-t*11)
def hat():t=T(.05);return hp(rg.normal(size=len(t)),6500)*np.exp(-t*90)
def whoosh(d=.6):
    t=T(d);s=rg.normal(size=len(t));e=np.sin(np.pi*(t/d)**1.7)**2;a=lp(s,500);b=lp(s,2600)-lp(s,500);k=(t/d);return (a*(1-k)*1.6+b*k*1.5)*e
def tick():t=T(.06);return (np.sin(2*np.pi*1700*t)+.5*np.sin(2*np.pi*2600*t))*np.exp(-t*110)
def pad(fs,d):
    t=T(d);s=sum(np.sin(2*np.pi*f*c*t+rg.random()*6)*a for f in fs for c,a in((1,1),(1.004,.7),(2.001,.22)));return lp(s,1400)*np.minimum(1,t/.35)*np.minimum(1,(d-t)/.4)
def pluck(f):t=T(.5);return (np.sin(2*np.pi*f*t)+.35*np.sin(4*np.pi*f*t))*np.exp(-t*9)
A=[110,164.8,220,261.6];Fm=[87.3,174.6,220,261.6];C=[130.8,196,261.6,329.6];G=[98,196,246.9,293.7]
add(pad(A,3.2),0,.045)
for i,ch in enumerate([Fm,C,G,A,Fm,C,G,A,A]):add(pad(ch,2.3),3+i*2,.05)
for b in np.arange(3,18.5,.5):
    add(kick(),b,.62)
    add(hat(),b+.25,.10,.4)
    if b%1==.5:add(hat(),b,.12,-.3)
pat=[0,2,3,1]
for i in range(62):
    b=3+i*.25;ch=[Fm,C,G,A][int((b-3)//2)%4]
    if i%4!=1:add(pluck(ch[pat[i%4]]*2),b,.075,.5*(-1)**i)
for t in(2.45,5.7,7.7,9.7,12.2):add(whoosh(),t,.32)
add(whoosh(2.4),.3,.14)
add(kick(),0,.8)
for f in(3,10,17,22,26,30,46):add(tick(),10+f/30,.12)
add(tick(),8-2+36/30,.12)
add(kick(),18.5,.9)
for i,f in enumerate((440,523.25,659.25)):add(pluck(f),18.5+i*.12,.14)
x=np.tanh(x*1.15);x*=.79/np.abs(x).max();f=int(.6*R);x[-f:]*=np.linspace(1,0,f)[:,None]
w=wave.open('assets/ton.wav','wb');w.setnchannels(2);w.setsampwidth(2);w.setframerate(R);w.writeframes((x*32767).astype('<i2').tobytes());w.close()
