import {chromium} from 'playwright-core';import fs from 'fs';
const [,,w,h,a,b,st,out]=process.argv;fs.mkdirSync(out,{recursive:true});
const br=await chromium.launch({executablePath:'/usr/bin/google-chrome',args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
const p=await br.newPage();p.on('pageerror',e=>console.log(e.message));await p.goto('file:///tmp/paint/i.html?w='+w+'&h='+h);
const t=Date.now();let n=0;for(let f=+a;f<+b;f+=+st){const o=out+'/'+String(f).padStart(4,'0')+'.jpg';if(fs.existsSync(o))continue;const d=await p.evaluate(f=>window.draw(f),f);fs.writeFileSync(o,Buffer.from(d.split(',')[1],'base64'));n++}
console.log('ms/frame',(Date.now()-t)/n);await br.close();