// node tools/shots.cjs <page> <outdir> '<json array of [name,opts]>' [w h]
(async()=>{const [,,page,out,js,w=1600,h=900]=process.argv;const fs=require('fs');fs.mkdirSync(out,{recursive:true});const {chromium}=require('playwright');const {serve}=await import('./server.mjs');const s=await serve();
const b=await chromium.launch({args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});const p=await b.newPage({viewport:{width:+w,height:+h}});p.on('console',m=>{const t=m.text();if(!/GPU stall/.test(t))console.log(t)});p.on('pageerror',async e=>{console.log('PAGE ERROR',e.message,(e.stack||'').split('\n').slice(0,4).join('\n'));await b.close();process.exit(1);});
const t0=Date.now();await p.goto(`http://127.0.0.1:${s.port}/${page}`);await p.waitForFunction('window.ready',null,{timeout:40000});console.log('load',Date.now()-t0);
for(const [n,o] of JSON.parse(js)){const t=Date.now();await p.evaluate(async(o)=>{await window.shot(o)},o);await p.screenshot({path:`${out}/${n}.png`});console.log(n,Date.now()-t);}
await b.close();s.close();})()
