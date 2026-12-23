// From words to movements. Ports of speak/prosody.py, speak/say.py and learn/motor.py; tests/test_page.py checks them against Python.
const PHONES='SIL AA AE AH AO AW AX AY B CH D DH EH ER EY F G HH IH IY JH K L M N NG OW OY P R S SH T TH UH UW V W Y Z ZH'.split(' '), PID=Object.fromEntries(PHONES.map((p,i)=>[p,i]));
const NA=12, GLO=11, NF=PHONES.length+26;
const REST=[.25,.5,.5,.6,.42,.5,.35,.26,.3,.5,0,.55], FADE=[.030,.024,.024,.016,.016,.030,.016,.024,.022,.050,.016,.012], SIGMA=1.7;
const phoneId=p=>p==='AH0'?PID.AX:PID[p.replace(/\d$/,'')];
// numbers that page/data.py stored as text, two bytes each
const shorts=t=>{ const s=atob(t); return new Int16Array(Uint8Array.from(s,c=>c.charCodeAt(0)).buffer); };
// ---- rhythm and melody
function flatten(words){
  const rows=[], phrases=[]; let a=0; words.forEach((w,i)=>{ if(w.brk||i===words.length-1){ phrases.push([a,i,w.brk||'.']); a=i+1; } });
  const syl=words.map(w=>Math.max(1,w.phones.filter(p=>/\d$/.test(p)).length)), total=syl.reduce((x,y)=>x+y,0); let done=0;
  for(const [a,b,brk] of phrases){ let n=0,s=0; for(let i=a;i<=b;i++) n+=syl[i];
    for(let i=a;i<=b;i++){ let k=0; const nv=syl[i], P=words[i].phones;
      P.forEach((p,j)=>{ const v=/\d$/.test(p), st=v?+p[p.length-1]:0, q=Math.min(k,nv-1);
        rows.push({p:phoneId(p),v,st,func:words[i].func,first:j===0,last:j===P.length-1,nsyl:nv,k:q,fromstart:s+q,toend:n-1-s-q,brk,frac:(done+s)/Math.max(1,total),n,word:i,lastword:i===b,final:b===words.length-1}); if(v) k++; }); s+=nv; }
    done+=n; }
  return rows;
}
function prosodyFeatures(rows){ const T=rows.length, X=new Float32Array(NF*T), o=PHONES.length;
  rows.forEach((r,t)=>{ X[r.p*T+t]=1;
    [r.v,r.st===1,r.st===2,r.v&&r.st===0,r.func,r.first,r.last,r.nsyl===1,r.nsyl===2,r.nsyl>=3,r.k===0,r.k===r.nsyl-1,r.fromstart===0,r.fromstart===1,Math.min(r.fromstart,12)/12,r.toend===0,r.toend===1,Math.min(r.toend,12)/12,
     r.brk===',',r.brk==='.',r.brk==='?',r.brk==='!',r.frac,r.lastword,r.final,Math.min(r.n,20)/20].forEach((v,i)=>{ X[(o+i)*T+t]=+v; }); }); return X; }
class Rhythm{ constructor(d){ this.info=d.info; this.L=d.layers.map(l=>({W:typeof l.w==='string'?Float32Array.from(shorts(l.w),x=>x*l.unit):Float32Array.from(l.w),shape:l.shape,b:l.b})); }
  run(X,T){ let C=NF,x=X; this.L.forEach((l,i)=>{ const y=conv(l.W,l.shape,l.b,x,C,T); if(i<this.L.length-1) for(let k=0;k<y.length;k++){ y[k]=Math.max(y[k],0); if(i) y[k]+=x[k]; } x=y; C=l.shape[0]; }); return x; } }
const LEAD=.10,TAIL=.25,PAUSE={',':.17,'.':.42,'?':.42,'!':.42},SPREAD=[1.12,1.35],SHORTEST=.035;
const KER=(()=>{ const k=[]; for(let i=-6;i<=6;i++) k.push(Math.exp(-i*i/(2*SIGMA*SIGMA))); const s=k.reduce((a,b)=>a+b); return k.map(x=>x/s); })();
function smooth(x,off=0,stride=1,n=x.length){ const o=new Float64Array(n); for(let i=0;i<n;i++){ let s=0; for(let j=-6;j<=6;j++) s+=KER[j+6]*x[off+stride*Math.min(n-1,Math.max(0,i+j))]; o[i]=s; } return o; }
function planSpeech(text,lex,rhythm,{pitch=118,speed=1,range=1}={}){
  const words=transcribe(text,lex); if(!words.length) return null; const rows=flatten(words), T=rows.length, y=rhythm.run(prosodyFeatures(rows),T), mean=rhythm.info.mean_logdur;
  const phones=[0],dur=[LEAD],where=[-1],px=[],py=[]; let t=LEAD;
  rows.forEach((r,i)=>{ const d=Math.max(Math.exp(mean+SPREAD[0]*(y[i]-mean))/speed,SHORTEST); for(let q=0;q<3;q++){ px.push(t+d*(2*q+1)/6); py.push(y[(1+q)*T+i]); }
    phones.push(r.p); dur.push(d); where.push(r.word); t+=d; if(r.last){ const b=words[r.word].brk; if(b&&i<T-1){ const s=PAUSE[b]/speed; phones.push(0); dur.push(s); where.push(-1); t+=s; } } });
  phones.push(0); dur.push(TAIL); where.push(-1); const bounds=[0]; dur.forEach(d=>bounds.push(bounds[bounds.length-1]+d));
  const F=Math.ceil(bounds[bounds.length-1]*FPS); let f=new Float64Array(F); for(let i=0,k=0;i<F;i++){ const s=(i+.5)/FPS; while(k<px.length-1&&px[k+1]<=s) k++; f[i]=s<=px[0]?py[0]:k>=px.length-1?py[py.length-1]:py[k]+(py[k+1]-py[k])*(s-px[k])/(px[k+1]-px[k]); }
  f=smooth(smooth(smooth(f))); return {phones,bounds,f0:f.map(x=>pitch*Math.exp(SPREAD[1]*range*x)),words,where};
}
// ---- movements
const ISV=PHONES.map(p=>VOWEL2.has(p)||p==='AX');
// a consonant has two plans: one used before a vowel, one elsewhere (numbered PHONES.length higher)
const planIndex=phones=>phones.map((p,i)=>p>0&&!ISV[p]&&!ISV[phones[i+1]||0]?p+PHONES.length:p);
// late in practice the plans learned to bend toward their neighbours (learn/motor.py, Plans.string)
const TWO=new Set(['AY','AW','OY','EY','OW','CH','JH'].map(p=>PID[p])), lim=(x,a,b)=>Math.min(b,Math.max(a,x));
// the table comes from page/data.py as text: units of 1/8000, two bytes each, [plan][feature][40]
function bendTable(C){ const R=C.time.length, x=shorts(C.own); return Array.from({length:x.length/R/40},(_,q)=>Array.from({length:R},(_,r)=>Float32Array.from(x.subarray((q*R+r)*40,(q*R+r+1)*40),v=>v/8000))); }
function stringPlans(pl,phones,bounds){ const ix=planIndex(phones), C=pl.C; if(C&&typeof C.own==='string') C.own=bendTable(C); if(!C) return ix.map(q=>({T:pl.T[q],W:pl.W[q],D:pl.D[q]}));
  return ix.map((q,s)=>{ const b=C.before[s?phones[s-1]:0], a=C.after[phones[s+1]||0], d=lim(Math.log(Math.max(bounds[s+1]-bounds[s],.02)/.08),-1.2,1.2), two=TWO.has(q%PHONES.length), k=two?24:12, x=new Float64Array(k+16);
    b.forEach((v,r)=>{ const h=Math.tanh(v+a[r]+d*C.time[r]), o=C.own[q][r]; for(let i=0;i<x.length;i++) x[i]+=h*o[i]; });
    const T1=pl.T[q][0].map((t,i)=>lim(t+x[i],-.05,1.05)), T2=two?pl.T[q][1].map((t,i)=>lim(t+x[12+i],-.05,1.05)):T1;
    return {T:[T1,T2],W:pl.W[q].map((w,i)=>lim(w/3+x[k+i],-1.2,1.2)*3),D:pl.D[q].map((e,i)=>lim(e/.05+x[k+12+i],-1.2,1.2)*.05)}; }); }
function movements(pl,phones,bounds,F){
  const S=phones.length,out=new Float32Array(F*NCTL);
  const seg=stringPlans(pl,phones,bounds).map((p,s)=>{ const D=p.D,on=bounds[s],off=bounds[s+1],a0=on+D[0],a1=Math.max(off+D[1],a0+.01),g0=on+D[2],g1=Math.max(off+D[3],g0+.01); return {T0:p.T[0],T1:p.T[1],w:p.W.map(Math.exp),on,dur:off-on,a0,a1,g0,g1}; });
  const fade=pl.F||FADE, far=14*Math.max(...fade);                                  // pl.F: learned reach of each articulator
  for(let a=0;a<NA;a++){ const x=new Float64Array(F), fd=fade[a];
    for(let i=0;i<F;i++){ const t=(i+.5)/FPS; let num=0,den=0;
      for(let s=0;s<S;s++){ const g=seg[s], b0=a===GLO?g.g0:g.a0, b1=a===GLO?g.g1:g.a1, out_=Math.max(0,b0-t,t-b1); let w=1e-9; if(out_<far) w+=g.w[a]*Math.exp(-out_/fd); else if(out_>far+.5) continue;
        let r=Math.min(1,Math.max(0,((t-g.on)/g.dur-.3)/.45)); r=r*r*(3-2*r); num+=w*(g.T0[a]+(g.T1[a]-g.T0[a])*r); den+=w; }
      x[i]=num/den; }
    const y=smooth(x); for(let i=0;i<F;i++) out[i*NCTL+a]=y[i]; }
  return out;
}
function breathCurve(phones,bounds,F,level){ const p=new Float64Array(F); phones.forEach((q,i)=>{ if(q!==0){ const on=bounds[i]-.03,off=bounds[i+1]+.02; for(let f=Math.max(0,Math.floor((on-.08)*FPS));f<Math.min(F,Math.ceil((off+.08)*FPS));f++){ const t=(f+.5)/FPS; p[f]=Math.max(p[f],Math.min(1,Math.max(0,1-Math.max(on-t,t-off)/.07))); } } }); return smooth(p.map(x=>level*x*x*(3-2*x))); }
function controlsFor(pl,score,level=8){ const {phones,bounds,f0}=score,F=f0.length,c=movements(pl,phones,bounds,F),b=breathCurve(phones,bounds,F,level); for(let i=0;i<F;i++){ c[i*NCTL+IX.F0]=f0[i]; c[i*NCTL+IX.PLU]=b[i]; } return c; }
// the words as they were typed, if they can be matched one to one, else the words as they are spoken
function wordsShown(text,words){ const t=text.trim().split(/\s+/).filter(x=>/[a-z0-9]/i.test(x)), bare=x=>x.toLowerCase().replace(/[^a-z']/g,''); if(t.length===words.length&&t.every((x,i)=>bare(x)===bare(words[i].word))) return t;
  return words.map((w,i)=>{ const first=i===0||/[.?!]/.test(words[i-1].brk||''), s=w.word==='i'||first?w.word[0].toUpperCase()+w.word.slice(1):w.word; return s+(w.brk||''); }); }
// random babble stored 50 times a second (film/babble_scene.py) -> the same kind of object as a planned sentence, and its controls
function babbled(q){ const K=4, n=(q.frames-1)*K, c=new Float32Array(n*NCTL); for(let f=0;f<n;f++){ const i=Math.floor(f/K), a=f/K-i; for(let k=0;k<NCTL;k++) c[f*NCTL+k]=q.controls[i*NCTL+k]*(1-a)+q.controls[(i+1)*NCTL+k]*a; }
  const phones=[], bounds=[0]; for(const m of q.marks){ if(m.t0>bounds[bounds.length-1]+1e-6){ phones.push(0); bounds.push(m.t0); } phones.push(m.sure>.5?PID[m.phone]:0); bounds.push(m.t1); } phones.push(0); bounds.push(n/FPS); return {controls:c,plan:{phones,bounds,words:[],where:phones.map(()=>-1),f0:new Float32Array(n)}}; }
