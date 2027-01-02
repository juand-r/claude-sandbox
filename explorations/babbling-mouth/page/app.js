// The page: typing, playing, drawing. Physics is in engine.js, movements in speech.js, the drawing in mouth.js.
{
const $=id=>document.getElementById(id), clamp=(x,a,b)=>Math.min(b,Math.max(a,x)), mix=(a,b,t)=>a+(b-a)*t;
const IPA={AA:'ɑ',AE:'æ',AH:'ʌ',AO:'ɔ',AW:'aʊ',AX:'ə',AY:'aɪ',B:'b',CH:'tʃ',D:'d',DH:'ð',EH:'ɛ',ER:'ɝ',EY:'eɪ',F:'f',G:'ɡ',HH:'h',IH:'ɪ',IY:'i',JH:'dʒ',K:'k',L:'l',M:'m',N:'n',NG:'ŋ',OW:'oʊ',OY:'ɔɪ',P:'p',R:'ɹ',S:'s',SH:'ʃ',T:'t',TH:'θ',UH:'ʊ',UW:'u',V:'v',W:'w',Y:'j',Z:'z',ZH:'ʒ',SIL:''};
const COL={skin:'#e98f86',flesh:'#c65a5c',bone:'#f7e6d2',bone2:'#d8716c',tooth:'#ffffff',air:'#2a1020',high:'#ffd23f',low:'#7fd1ff',tongue:'#f06f73',tongueLight:'#ff9d98',velum:'#ee8a83',fold:'#ffe3dc',edge:'#7d2f3c'};
const CHOIRCOL=[['#e98f86','#c65a5c','#f06f73'],['#dd9a6c','#a85d44','#ee7d62'],['#c98aa0','#8f4a68','#e8718c'],['#b87d6d','#7b4140','#d9605f']];
const nap=()=>new Promise(r=>{ const c=new MessageChannel(); c.port1.onmessage=()=>r(); c.port2.postMessage(0); });
const quiet=matchMedia('(prefers-reduced-motion: reduce)').matches;
let D=null, lex=null, rhythm=null, module=null, body=null, stage=null, voices={}, busy=0, take=null, mode='type';
const pose=Float32Array.from(REST.slice(0,11).concat([.55,120,0])), player=$('player');

// ---------- loading
async function get(url,kind='json',progress){ const r=await fetch(url); if(!r.ok) throw new Error(url+' '+r.status); if(!progress||!r.body) return kind==='json'?r.json():kind==='text'?r.text():r.arrayBuffer();
  const rd=r.body.getReader(), parts=[]; let n=0; for(;;){ const {done,value}=await rd.read(); if(done) break; parts.push(value); n+=value.length; progress(n); } const b=new Blob(parts); return kind==='json'?JSON.parse(await b.text()):kind==='text'?b.text():b.arrayBuffer(); }
const bar=x=>{ $('wait').firstElementChild.style.width=(100*x)+'%'; };
function dictionary(txt){ const [head,...L]=txt.split('\n'), sym=head.split(' '), M=new Map(); for(const l of L){ const i=l.indexOf(' '); if(i>0) M.set(l.slice(0,i),l.slice(i+1)); } const code=new Map(sym.map((s,i)=>[String.fromCharCode(33+i),s])); return {get:w=>{ const c=M.get(w); return c===undefined?undefined:[...c].map(x=>code.get(x)).join(' '); }}; }
const bytes=q=>Uint8Array.from(atob(q.bytes),c=>c.charCodeAt(0));
const wasm=()=>{ const s=atob(VOICE_WASM), b=new Uint8Array(s.length); for(let i=0;i<s.length;i++) b[i]=s.charCodeAt(i); return WebAssembly.compile(b); };
const voiceOf=b=>voices[b.id]||(voices[b.id]=new Voice(module,b.anatomy));

// ---------- making a sentence
let own=true; const finished=()=>D.stages[D.stages.length-1], plansOf=(st,b)=>own&&b.plans&&st===finished()?b.plans:st.plans;       // own: a throat uses what it learned by practising itself
async function make(text,st=stage,b=body){
  const me=++busy, v=voiceOf(b); let plan, c; if(st.babble){ st.data=st.data||await get(st.babble); ({plan,controls:c}=babbled(st.data)); } else { plan=planSpeech(text,lex,rhythm,{pitch:b.pitch*+$('pitch').value,speed:b.speed*+$('speed').value,range:b.range||1}); if(!plan) return null; c=controlsFor(plansOf(st,b),plan,b.breath); }
  const F=plan.f0.length, inside=new Float32Array(F*NV), low=new Float32Array(NV); let out;
  const t0=performance.now(); let slice=t0;
  for(const s of v.speak(c,1,(f,p)=>{ for(let k=0;k<NV;k++){ low[k]+=.35*(p[k]-low[k]); inside[f*NV+k]=low[k]; } })){ out=s.out; if(performance.now()-slice>14){ bar(s.done); await nap(); if(me!==busy) return null; slice=performance.now(); } }
  bar(0); let top=1e-6; for(const x of out) top=Math.max(top,Math.abs(x)); const env=new Float32Array(F); for(let f=0;f<F;f++){ let s=0; for(let i=0;i<FRAME;i++) s+=out[f*FRAME+i]**2; env[f]=Math.sqrt(s/FRAME)/top; }
  return {plan,c,F,out,top,env,inside,body:b,took:performance.now()-t0};
}
function wav(x,top){ const n=x.length,b=new DataView(new ArrayBuffer(44+2*n)),w=(o,s)=>[...s].forEach((c,i)=>b.setUint8(o+i,c.charCodeAt(0))); w(0,'RIFF');b.setUint32(4,36+2*n,true);w(8,'WAVEfmt ');b.setUint32(16,16,true);b.setUint16(20,1,true);b.setUint16(22,1,true);b.setUint32(24,FS,true);b.setUint32(28,2*FS,true);b.setUint16(32,2,true);b.setUint16(34,16,true);w(36,'data');b.setUint32(40,2*n,true); const g=.82/top*32767; for(let i=0;i<n;i++) b.setInt16(44+2*i,x[i]*g,true); return URL.createObjectURL(new Blob([b],{type:'audio/wav'})); }
const hush=wav(new Float32Array(240),1); let unlocked=false, clock=null;
async function say(text,st=stage,b=body,hidden=false){
  if(!D) return; if(!unlocked){ unlocked=true; player.src=hush; player.play().catch(()=>{ unlocked=false; }); }        // phones allow sound only from a touch: wake the player now
  if(mode==='hand') setMode('type'); if(hidden){ player.pause(); $('words').replaceChildren(); $('now').textContent=''; } $('speak').disabled=true;
  try{ if(!lex) await ready; const t=await make(text,st,b); if(!t){ return; } take=t; t.hidden=hidden; $('words').replaceChildren(...(hidden||st.babble?[]:wordsShown(text,t.plan.words)).map(w=>{ const s=document.createElement('span'); s.textContent=w+' '; return s; }));
    if(t.url) URL.revokeObjectURL(t.url); t.url=wav(t.out,t.top); player.src=t.url; clock=null; await player.play(); }
  catch(e){ if(e.name!=='AbortError'){ $('words').textContent='That did not work: '+e.message; throw e; } } finally { $('speak').disabled=false; }
}

// ---------- drawing
const canvas=$('head'), G=canvas.getContext('2d'); let W=0,H=0,dpr=1,view=null,waves=[],bodyMix={from:null,t:1};
function fit(cv){ const r=cv.getBoundingClientRect(), d=Math.min(2,devicePixelRatio||1), w=Math.round(r.width*d), h=Math.round(r.height*d); if(cv.width!==w||cv.height!==h){ cv.width=w; cv.height=h; } return [w,h,d]; }
function drawStage(ctl,{pressure=null,gap=0,loud=0,handles=null}={}){
  [W,H,dpr]=fit(canvas); const dark=getComputedStyle(document.documentElement).colorScheme, bg=getComputedStyle(document.body).backgroundColor; G.fillStyle=bg; G.fillRect(0,0,W,H);
  const v=voiceOf(body), geo=v.geometry(ctl), s=Math.min(W/19.5,H/18.2)*(body.zoom||1), x=W*.56, y=H*.47; view={x,y,s,geo,an:v.an};
  for(const w of waves){ G.beginPath(); G.arc(x+s*5.6*v.an.oral+w.r*.1,y-s*.1,w.r,-.62,.62); G.strokeStyle=COL.edge; G.globalAlpha=w.a; G.lineWidth=w.w; G.stroke(); } G.globalAlpha=1;
  drawHead(G,geo,{...v.an,muzzle:body.muzzle},{x,y,s},COL,{gap,pressure,gain:1/9000});
  if(handles) for(const h of handles){ const q=handleAt(h); G.beginPath(); G.arc(q[0],q[1],s*(h===held?.62:.46),0,TAU); G.fillStyle='#fff'; G.globalAlpha=.9; G.fill(); G.globalAlpha=1; G.lineWidth=s*.13; G.strokeStyle='#a3123a'; G.stroke(); }
}
function frameAt(t,T){ const f=clamp(t*FPS-.5,0,T.F-1.001), i=Math.floor(f), a=f-i, c=new Float32Array(NCTL); for(let k=0;k<NCTL;k++) c[k]=mix(T.c[i*NCTL+k],T.c[(i+1)*NCTL+k],a); return [c,i]; }
let last=0, shown=-1;
function tick(now){ requestAnimationFrame(tick); if(!D) return; const dt=Math.min(.05,(now-last)/1000); last=now; const r=canvas.getBoundingClientRect(); if(r.bottom<0||r.top>innerHeight) return;
  for(const w of waves){ w.r+=dt*W*.5; w.a-=dt*.75; } waves=waves.filter(w=>w.a>0);
  if(mode==='hand'){ handFrame(dt); return; }
  if(take&&!player.paused&&!player.ended&&player.src===take.url){
    const a=player.currentTime; if(!clock||Math.abs(clock.t+(now-clock.now)/1000-a)>.12) clock={t:a,now}; const t=clock.t+(now-clock.now)/1000, [c,i]=frameAt(t,take); pose.set(c); const loud=take.env[i]; if(!quiet&&loud>.12&&(!waves.length||waves[waves.length-1].r>W*.05)) waves.push({r:W*.012,a:.25+.6*loud,w:dpr*(1+3*loud)});
    drawStage(c,{pressure:take.inside.subarray(i*NV,(i+1)*NV),gap:.12*loud,loud});
    const P=take.plan; let s=0; while(s<P.phones.length-1&&P.bounds[s+1]<=t) s++; if(s!==shown){ shown=s; $('now').textContent=take.hidden?'':IPA[PHONES[P.phones[s]]]; const w=P.where[s]; [...$('words').children].forEach((e,j)=>{ e.className=j===w?'on':j<w||(w<0&&s>0&&j<=P.where[s-1])?'past':''; }); }
  } else { const rest=[.12,.5,.5,.6,.42,.5,.16,.26,.35,.5,0,.6,120,0]; for(let k=0;k<NCTL;k++) pose[k]+=(rest[k]-pose[k])*Math.min(1,dt*5); const p=pose.slice(); if(!quiet) p[IX.LAR]+=.12*Math.sin(now/1400); if(shown!==-1&&take&&player.ended){ shown=-1; $('now').textContent=''; [...$('words').children].forEach(e=>{ e.className='past'; }); } drawStage(p); }
}

// ---------- moving it by hand
const HANDLES={body:['TBX','TBY'],tip:['TTX','TTY'],jaw:['JAW'],lip:['LAP','LPR'],velum:['VEL']}; let held=null, live=null, sounding=false;
const pointOf=(h,geo)=>{ const P=geo.pose; if(h==='body') return [P.bx+.1,P.by+P.rb*.75]; if(h==='tip') return [P.tx-.05,P.ty+.05]; if(h==='jaw'){ const c=Math.cos(P.jaw),s=Math.sin(P.jaw); return [-5+c*10.1-s*7.2,4.2-s*10.1-c*7.2]; } if(h==='lip') return [5.65+.85*Math.max(P.pro,0),.22-.7*Math.max(P.lip,0)-.55]; return [-2.75+.5*P.drop,1.7-1.5*P.drop]; };
const toPix=([x,y])=>headMap(view.an,view)(x,y);
const handleAt=h=>toPix(pointOf(h,view.geo));
function pull(h,target){ // find the control values that bring this part under the finger
  const names=HANDLES[h], v=voiceOf(body); for(let it=0;it<4;it++){ const p0=toPix(pointOf(h,v.geometry(pose))), e=[target[0]-p0[0],target[1]-p0[1]], J=names.map(n=>{ const q=pose.slice(), d=q[IX[n]]>.9?-.06:.06; q[IX[n]]+=d; const p=toPix(pointOf(h,v.geometry(q))); return [(p[0]-p0[0])/d,(p[1]-p0[1])/d]; });
    if(names.length===1){ const j=J[0], g=(j[0]*e[0]+j[1]*e[1])/(j[0]**2+j[1]**2+1e-6); pose[IX[names[0]]]=clamp(pose[IX[names[0]]]+g,0,1); }
    else { const [a,b]=J, l=view.s*view.s*.02, A=a[0]**2+a[1]**2+l, B=a[0]*b[0]+a[1]*b[1], C=b[0]**2+b[1]**2+l, u=a[0]*e[0]+a[1]*e[1], w=b[0]*e[0]+b[1]*e[1], d=A*C-B*B; pose[IX[names[0]]]=clamp(pose[IX[names[0]]]+(C*u-B*w)/d,0,1); pose[IX[names[1]]]=clamp(pose[IX[names[1]]]+(A*w-B*u)/d,0,1); } } }
const spot=e=>{ const r=canvas.getBoundingClientRect(); return [(e.clientX-r.left)*dpr,(e.clientY-r.top)*dpr]; };
canvas.addEventListener('pointerdown',e=>{ if(mode!=='hand') return; const p=spot(e); let best=1e9; for(const h in HANDLES){ const q=handleAt(h), d=Math.hypot(q[0]-p[0],q[1]-p[1]); if(d<best){ best=d; held=h; } } canvas.setPointerCapture(e.pointerId); wakeLive(); pull(held,p); e.preventDefault(); });
canvas.addEventListener('pointermove',e=>{ if(mode==='hand'&&held) pull(held,spot(e)); });
for(const k of ['pointerup','pointercancel']) canvas.addEventListener(k,()=>{ held=null; });
function wakeLive(){ if(live){ live.ctx.resume(); return; } if(navigator.audioSession) navigator.audioSession.type='playback'; const C=window.AudioContext||window.webkitAudioContext, ctx=new C(), gain=ctx.createGain(); gain.gain.value=5; gain.connect(ctx.destination); live={ctx,gain,at:0,breath:0,voice:null,body:null}; }
function pump(){ // make the next few hundredths of a second and queue them
  if(!live||mode!=='hand') return; if(live.body!==body){ live.voice=new Voice(module,body.anatomy); live.voice.start(3); live.body=body; }
  const want=held||sounding?+$('hbreath').value:0, now=live.ctx.currentTime; if(live.at<now+.01) live.at=now+.05; if(want===0&&live.breath<.02) return;
  while(live.at<now+.11){ live.breath+=(want-live.breath)*.25; const c=pose.slice(); c[IX.GLO]=+$('hglo').value; c[IX.F0]=+$('hpitch').value*body.pitch/D.bodies[0].pitch; c[IX.PLU]=live.breath; const n=480, x=live.voice.steer(c,n), b=live.ctx.createBuffer(1,n,FS); b.getChannelData(0).set(x); let s=0; for(const q of x) s+=q*q; live.loud=Math.min(1,Math.sqrt(s/n)*22);
    const src=live.ctx.createBufferSource(); src.buffer=b; src.connect(live.gain); src.start(live.at); live.at+=n/FS; const k=live.voice.peek(); live.p=live.p||new Float32Array(NV); for(let i=0;i<NV;i++) live.p[i]+=.4*(k[i]-live.p[i]); } }
setInterval(pump,25);
function handFrame(dt){ const loud=live&&live.breath>.05?live.loud||0:0; if(!quiet&&loud>.1&&(!waves.length||waves[waves.length-1].r>W*.05)) waves.push({r:W*.012,a:.25+.6*loud,w:dpr*(1+3*loud)}); drawStage(pose,{handles:Object.keys(HANDLES),pressure:live&&live.breath>.05?live.p:null,gap:.12*loud}); }
function setMode(m){ mode=m; const h=m==='hand'; $('hand').setAttribute('aria-pressed',h); $('byhand').hidden=!h; $('tune').hidden=h; canvas.style.touchAction=h?'none':'auto'; $('now').textContent=''; if(h){ player.pause(); pose.set([.35,.5,.5,.6,.42,.5,.5,.26,0,.5,0]); wakeLive(); } else { sounding=false; $('hold').setAttribute('aria-pressed',false); if(live) live.ctx.suspend(); } }
$('hand').onclick=()=>setMode(mode==='hand'?'type':'hand'); $('hold').onclick=()=>{ sounding=!sounding; $('hold').setAttribute('aria-pressed',sounding); wakeLive(); };

// ---------- controls and texts
function pick(list,id,fn){ return list.map(o=>{ const b=document.createElement('button'); b.type='button'; b.textContent=o.name; b.setAttribute('aria-pressed',o===id()); b.onclick=()=>fn(o); return b; }); }
const WAYS=[{name:"With the adult's movements"},{name:'After practice in this throat'}], again=()=>{ showBodies(); if(mode==='type') say($('line').value||D.sentences[0]); };
function showBodies(){ $('bodies').replaceChildren(...pick(D.bodies,()=>body,b=>{ body=b; live&&(live.body=null); again(); })); $('own').hidden=!body.plans; $('own').replaceChildren(...pick(WAYS,()=>WAYS[+own],w=>{ own=w===WAYS[1]; again(); })); }
$('ask').addEventListener('submit',e=>{ e.preventDefault(); say($('line').value); });
let turn=0; $('other').onclick=()=>{ turn=(turn+1)%D.sentences.length; $('line').value=D.sentences[turn]; say(D.sentences[turn]); };
const el=(tag,text,cls)=>{ const e=document.createElement(tag); if(text!==undefined) e.textContent=text; if(cls) e.className=cls; return e; };
function meter(box,rows,max){ box.replaceChildren(...rows.map(r=>{ const d=el('div',undefined,r.me?'me':''), i=el('i'); i.style.width=(100*r.value/max)+'%'; const b=el('span'); b.append(i); d.append(el('span',r.name),b,el('span',r.label)); return d; })); }
function texts(){ const T=D.texts; for(const k of ['learnlead','choirlead','choirnote','testlead','stepnote','bodynote']) if(T[k]) $(k).textContent=T[k];
  $('steps').replaceChildren(...D.stages.map(s=>{ const b=el('button'); b.type='button'; b.append(el('b',s.name),el('em',s.note)); b.onclick=()=>{ [...$('steps').children].forEach(x=>x.setAttribute('aria-pressed',x===b)); $('head').scrollIntoView({behavior:quiet?'auto':'smooth',block:'start'}); say(D.learnSentence,s); }; return b; }));
  meter($('curve'),D.stages.filter(s=>s.understood!==undefined).map((s,i,a)=>({name:s.name,value:s.understood,label:s.understood+'%',me:i===a.length-1})),100);
  meter($('wer'),T.understood||[],100); for(const [id,list] of [['learned',T.learned],['given',T.given]]) $(id).replaceChildren(...(list||[]).map(x=>el('li',x)));
  if(T.heard){ const t=el('table'); t.className='stack'; const h=t.createTHead().insertRow(); for(const x of ['It said','The judge heard']) h.append(el('th',x)); const b=t.createTBody(); for(const [x,y] of T.heard){ const r=b.insertRow(); r.insertCell().textContent=x; r.insertCell().textContent=y; } $('heard').replaceChildren(el('p',T.heardlead||''),t); }
  if(T.links) $('links').replaceChildren(...T.links.flatMap(([a,u],i)=>{ const l=el('a',a); l.href=u; return i?[' · ',l]:[l]; })); }

// ---------- a blind test for human ears: which words of a hidden sentence were understood?
const bare=t=>t.toLowerCase().replace(/[^a-z' ]/g,' ').split(/\s+/).filter(Boolean); let secret=null, tally=[0,0];
function matched(a,b){ const n=b.length, D_=[...Array(a.length+1)].map(()=>new Int32Array(n+1)); for(let i=1;i<=a.length;i++) for(let j=1;j<=n;j++) D_[i][j]=Math.max(D_[i-1][j],D_[i][j-1],D_[i-1][j-1]+(a[i-1]===b[j-1])); const hit=new Set(); for(let i=a.length,j=n;i&&j;){ if(a[i-1]===b[j-1]&&D_[i][j]===D_[i-1][j-1]+1){ hit.add(--i); j--; } else if(D_[i-1][j]>=D_[i][j-1]) i--; else j--; } return hit; }
function quiz(){ if(!D.quiz){ $('quiz').hidden=true; return; } $('quizlead').textContent=D.texts.quizlead||''; const best=D.stages[D.stages.length-1], play=()=>say(secret,best,D.bodies[0],true);
  $('qplay').onclick=()=>{ secret=D.quiz[Math.random()*D.quiz.length|0]; $('qtext').value=''; $('qout').textContent=''; $('qagain').disabled=$('qcheck').disabled=false; play(); }; $('qagain').onclick=play;
  $('qform').addEventListener('submit',e=>{ e.preventDefault(); if(!secret) return; const w=secret.split(' '), hit=matched(bare(secret),bare($('qtext').value)); tally[0]+=hit.size; tally[1]+=w.length; $('qout').replaceChildren('It said: ',...w.flatMap((x,i)=>[hit.has(i)?el('strong',x):el('span',x),' ']),`You got ${hit.size} of ${w.length} words. So far: ${Math.round(100*tally[0]/tally[1])}%.`); $('qcheck').disabled=true; }); }

// ---------- the choir
let song=null; async function choir(){ if(!D.choir) { $('choir').closest('section').hidden=true; return; } const A=$('hymn'); A.src=D.choir.audio; song={...D.choir,data:bytes(await get(D.choir.tracks))};
  song.cv=song.singers.map((s,i)=>{ const f=el('figure'), c=el('canvas'); f.append(c,el('figcaption',s.name)); $('choir').append(f); return c; }); let line=-1;
  const draw=()=>{ requestAnimationFrame(draw); const r=$('choir').getBoundingClientRect(); if(r.bottom<0||r.top>innerHeight) return; const t=A.currentTime, S=song, N=S.frames, f=clamp(t*S.fps,0,N-1.001), i=Math.floor(f), a=f-i;
    S.singers.forEach((s,k)=>{ const c=new Float32Array(NCTL); for(let q=0;q<11;q++) c[q]=mix(S.data[(k*N+i)*12+q],S.data[(k*N+i+1)*12+q],a)/255; const loud=S.data[(k*N+i)*12+11]/255, cv=S.cv[k], g=cv.getContext('2d'), [w,h]=fit(cv); g.fillStyle='#40182f'; g.fillRect(0,0,w,h); const v=voices['choir'+k]||(voices['choir'+k]=new Voice(module,s.anatomy)), K=CHOIRCOL[k]; drawHead(g,v.geometry(c),v.an,{x:w*.52,y:h*.45,s:w/17},{...COL,skin:K[0],flesh:K[1],tongue:K[2]},{gap:.12*loud}); });
    let l=-1; S.lines.forEach((q,j)=>{ if(t>=q.t-.3) l=j; }); if(l!==line){ line=l; $('lyric').textContent=l<0||A.paused&&t===0?'':S.lines[l].text; } }; requestAnimationFrame(draw); }

// ---------- start
const ready=(async()=>{
  const v=await get('data/voice.json'); module=await wasm(); rhythm=new Rhythm(await get('data/rhythm.json')); [...v.stages,...v.bodies].forEach(s=>{ if(s.plans) s.plans=v.plans[s.plans]; }); body=v.bodies[0]; stage=v.stages[v.stages.length-1]; D=v;
  if(!$('line').value) $('line').value=D.sentences[0]; showBodies(); texts(); quiz(); choir(); requestAnimationFrame(tick);
  const letters=new Letters(await get('data/letters.json')); lex=new Lexicon(dictionary(await get('data/words.txt','text',n=>bar(n/D.wordsBytes))),letters); bar(0);
  document.title='The babbling mouth'; window.READY=true;
})(); ready.catch(e=>{ $('words').textContent='The page could not start: '+e.message; throw e; });
}
