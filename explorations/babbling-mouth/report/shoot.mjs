// Take a picture of a page of this project. usage: node shoot.mjs /path/in/project.html OUT.png WIDTH HEIGHT [word in the title when ready]
import {createRequire} from 'module'; const require=createRequire('/'); const {chromium}=require('playwright'); import http from 'http'; import fs from 'fs'; import path from 'path';
const root=path.resolve(path.dirname(new URL(import.meta.url).pathname),'..'); const [,,url,out,w='1600',h='1000',wait='ready']=process.argv;
const mime={'.html':'text/html','.js':'text/javascript','.wasm':'application/wasm','.json':'application/json','.mp3':'audio/mpeg'};
const srv=http.createServer((q,r)=>{ const u=decodeURIComponent(q.url.split('?')[0]); const f=root+u; fs.readFile(f,(e,d)=>{ if(e){r.writeHead(404);r.end();return;} r.writeHead(200,{'content-type':mime[path.extname(f)]||'application/octet-stream'}); r.end(d); }); }).listen(0,async()=>{
 const b=await chromium.launch(); const p=await b.newPage({viewport:{width:+w,height:+h},deviceScaleFactor:2}); p.on('console',m=>console.log('console:',m.text())); p.on('pageerror',e=>console.log('error:',e.message));
 await p.goto('http://localhost:'+srv.address().port+url); try{ await p.waitForFunction(t=>document.title.includes(t),wait,{timeout:15000}); }catch(e){ console.log('timeout'); } await p.screenshot({path:out}); await b.close(); srv.close(); });
