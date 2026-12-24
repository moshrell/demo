// Снимает настоящие демо в телефонном размере, кадр за кадром по остановленным часам. node film.mjs <имя>
import {createRequire} from 'module';import {mkdirSync,rmSync} from 'fs';import {execFileSync} from 'child_process';
const r=createRequire('/opt/npm-tools/node_modules/');const {chromium}=r('playwright');
const FPS=30,ease=x=>x<0?0:x>1?1:x<.5?4*x*x*x:1-Math.pow(-2*x+2,3)/2;
const seg=(t,k)=>{for(let i=1;i<k.length;i++)if(t<=k[i][0]){const[a,b]=[k[i-1],k[i]];return a[1]+(b[1]-a[1])*ease((t-a[0])/(b[0]-a[0]))}return k.at(-1)[1]};
export const flug=t=>t<2.7?t/2.7*128:seg(t,[[2.7,128],[3.3,140],[3.6,140],[4.55,85],[5.05,85],[5.9,150]]);
const S={
 treppauf:{u:'http://localhost:8102/vorschau/immobilien/treppauf/',n:4.0,dt:1200,warm:9000,step:async(p,t)=>{const f=flug(t+2.4),h=[85,167,243,348].filter(s=>f>s).length;
   const u=.6+f*.032+h*1.1+(f===85?.5:0);await p.evaluate(u=>{const s=document.getElementById('fahrt');scrollTo({top:s.offsetTop+u*document.getElementById('buehne').clientHeight,behavior:'instant'})},u)}},
 gegenlauf:{u:'http://localhost:8101/vorschau/auto/gegenlauf/',n:2.0,dt:50,warm:7000,step:async(p,t,i)=>{if(t<1.1)await p.evaluate(y=>scrollTo({top:y,behavior:'instant'}),ease(t/1.0)*560);if(i===36)await p.evaluate(()=>[...document.querySelectorAll('button,label,a')].find(b=>b.innerText.trim()==='Bremsen'&&b.offsetParent)?.click())}},
 firstlinie:{u:'http://localhost:8101/vorschau/handwerk/firstlinie/',n:2.0,dt:120,warm:6000,step:async(p,t)=>{await p.evaluate(y=>scrollTo({top:y,behavior:'instant'}),700+(5600-700)*(t/2.0))}},
 wandlung:{u:'http://localhost:8101/vorschau/bau/wandlung/',n:2.3,dt:150,warm:6000,step:async(p,t,i)=>{const c={3:'Boden',10:'Wände',17:'Fenster',22:'Heizung',26:'Decke',30:'Elektrik'}[i];
   if(c)await p.evaluate(c=>[...document.querySelectorAll('button.strip')].find(b=>b.innerText.trim().startsWith(c)).click(),c);
   if(i===46)await p.evaluate(()=>[...document.querySelectorAll('button.tool--live')][0]?.click())}},
};
const only=process.argv[2],s=S[only];if(s){
const b=await chromium.launch({executablePath:'/usr/bin/google-chrome',args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
const c=await b.newContext({viewport:{width:390,height:800},deviceScaleFactor:2,isMobile:true,hasTouch:true});const p=await c.newPage();p.on('pageerror',e=>console.log('ERR',e.message));
await p.clock.install({time:new Date('2027-01-12T10:00:00')});await p.goto(s.u,{waitUntil:'load'});await p.waitForTimeout(s.warm);
if(only!=='wandlung'){await s.step(p,0,0);await p.waitForTimeout(3000)}
await p.clock.pauseAt(new Date('2027-01-12T10:05:00'));
const d=`/tmp/film/${only}`;rmSync(d,{recursive:true,force:true});mkdirSync(d,{recursive:true});const N=Math.round(s.n*FPS);const T=Date.now();
for(let i=0;i<N;i++){await s.step(p,i/FPS,i);await p.waitForTimeout(15);await p.clock.runFor(s.dt);
 await p.evaluate(dt=>document.getAnimations().forEach(a=>{try{a.pause();const e=a.effect?.getComputedTiming().endTime;const n=(a.currentTime||0)+dt;if(n>=e)a.finish();else a.currentTime=n}catch(x){}}),s.dt);
 await p.screenshot({path:`${d}/${String(i).padStart(4,'0')}.jpg`,type:'jpeg',quality:93})}
await b.close();
execFileSync('ffmpeg',['-v','error','-y','-framerate','30','-i',`${d}/%04d.jpg`,'-c:v','libx264','-crf','14','-preset','fast','-g','15','-pix_fmt','yuv420p',`/home/claude/hf/reel/assets/${only}.mp4`]);
console.log(only,N,'кадров',(Date.now()-T)/1000|0,'с')}
