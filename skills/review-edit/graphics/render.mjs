// Render overlay jobs from ov.html through headless Chrome (raw CDP, no deps) into full-frame 4K ProRes 4444 with alpha.
import {spawn} from 'node:child_process'; import fs from 'node:fs'; import path from 'node:path';
const DIR=path.dirname(new URL(import.meta.url).pathname), OUT=process.argv[2], ONLY=process.argv[3]?process.argv[3].split(','):null, STILL=process.env.STILL;
const jobs=JSON.parse(fs.readFileSync(DIR+'/jobs.json')).filter(j=>!ONLY||ONLY.includes(j.id));
const chrome=spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',['--headless=new','--remote-debugging-port=9337','--user-data-dir='+DIR+'/prof','--hide-scrollbars','--force-device-scale-factor=1','--window-size=3840,2160','about:blank'],{stdio:'ignore'});
const sleep=ms=>new Promise(r=>setTimeout(r,ms)); let ws;
for(let i=0;i<60;i++){try{const l=await (await fetch('http://127.0.0.1:9337/json/list')).json(); const p=l.find(x=>x.type=='page'); if(p){ws=new WebSocket(p.webSocketDebuggerUrl);break}}catch(e){} await sleep(250)}
await new Promise(r=>ws.onopen=r); let id=0; const pend={};
ws.onmessage=e=>{const m=JSON.parse(e.data); if(m.id&&pend[m.id]){pend[m.id](m);delete pend[m.id]}};
const send=(method,params={})=>new Promise(r=>{const i=++id; pend[i]=r; ws.send(JSON.stringify({id:i,method,params}))});
await send('Emulation.setDeviceMetricsOverride',{width:3840,height:2160,deviceScaleFactor:1,mobile:false});
await send('Emulation.setDefaultBackgroundColorOverride',{color:{r:0,g:0,b:0,a:0}});
await send('Page.enable'); await send('Page.navigate',{url:'file://'+DIR+'/ov.html'}); await sleep(1500);
await send('Runtime.evaluate',{expression:'document.fonts.ready.then(()=>1)',awaitPromise:true});
const IN={tag:.6,spec:.5,tick:.8,price:1.75,sub:2.95,glitch:99};
const shot=async(j,t)=>{await send('Runtime.evaluate',{expression:`render(${JSON.stringify(j)},${t})`}); const r=await send('Page.captureScreenshot',{format:'png'}); return Buffer.from(r.result.data,'base64')};
for(const j of jobs){
  if(STILL){ for(const t of STILL.split(',').map(Number)) fs.writeFileSync(`${OUT}/${j.id}@${t}.png`,await shot(j,Math.min(t,j.dur-0.01))); continue }
  const N=Math.round(j.dur*25), f=`${OUT}/OV ${j.id}.mov`;
  const ff=spawn('ffmpeg',['-v','error','-y','-f','image2pipe','-framerate','25','-c:v','png','-i','-','-c:v','prores_ks','-profile:v','4444','-qscale:v','9','-pix_fmt','yuva444p10le',f],{stdio:['pipe','inherit','inherit']});
  let hold=null, cap=0;
  for(let i=0;i<N;i++){const t=i/25; const st=t>=IN[j.type]&&t<j.dur-0.4;
    let b; if(st&&hold) b=hold; else {b=await shot(j,t); cap++; if(st) hold=b}
    if(!ff.stdin.write(b)) await new Promise(r=>ff.stdin.once('drain',r)) }
  ff.stdin.end(); await new Promise(r=>ff.on('close',r)); console.log(j.id,N,'frames',cap,'captured ->',f)}
ws.close(); chrome.kill();
