// Written English -> phonemes. A port of speak/text.py and speak/letters.py; tests/test_page.py checks that both agree.
const ONES='zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split(' ');
const TENS='zero ten twenty thirty forty fifty sixty seventy eighty ninety'.split(' ');
const ABBR={mr:'mister',mrs:'missus',ms:'miz',dr:'doctor',st:'saint',vs:'versus',etc:'et cetera',prof:'professor'};
const SYMBOL={'&':' and ','%':' percent ','+':' plus ','=':' equals ','@':' at ','$':' dollars ','#':' number '};
const FUNCTION=new Set(`a an the and or but nor so yet of in on at to for from by with as into onto upon over under than that this these those
i you he she it we they me him her us them my your his its our their is am are was were be been being do does did have has had
will would shall should can could may might must not no if then there here when where who whom which what while because
though although until till since about after before between through during without within up down out off just`.split(/\s+/));
const VOWEL2=new Set('AA AE AH AO AW AY EH ER EY IH IY OW OY UH UW'.split(' '));
function numberWords(n){
  if(n<0) return 'minus '+numberWords(-n); if(n<20) return ONES[n];
  if(n<100) return TENS[Math.floor(n/10)]+(n%10?' '+ONES[n%10]:''); if(n<1000) return ONES[Math.floor(n/100)]+' hundred'+(n%100?' and '+numberWords(n%100):'');
  for(const [z,name] of [[1e9,'billion'],[1e6,'million'],[1000,'thousand']]) if(n>=z) return numberWords(Math.floor(n/z))+' '+name+(n%z?' '+numberWords(n%z):'');
}
function ordinal(n){
  const w=numberWords(n), irr={one:'first',two:'second',three:'third',five:'fifth',eight:'eighth',nine:'ninth',twelve:'twelfth'}, i=w.lastIndexOf(' '), head=i<0?'':w.slice(0,i); let last=w.slice(i+1);
  last=irr[last]||(last.endsWith('y')?last.slice(0,-1)+'ieth':last+'th'); return (head+' '+last).trim();
}
function expandText(text){
  let t=text.replace(/\u2019/g,"'").replace(/\u2018/g,"'").replace(/[\u201c\u201d"]/g,' ').replace(/[\u2013\u2014]|--/g,', ').toLowerCase();
  t=t.replace(new RegExp('\\b('+Object.keys(ABBR).join('|')+')\\.','g'),(m,a)=>ABBR[a]);
  t=t.replace(/(\d),(?=\d{3})/g,'$1');
  t=t.replace(/\$(\d+)(?:\.(\d\d))?/g,(m,a,c)=>numberWords(+a)+(a==='1'?' dollar':' dollars')+(c?` and ${numberWords(+c)} cents`:''));
  t=t.replace(/\b(\d+)(?:st|nd|rd|th)\b/g,(m,a)=>ordinal(+a));
  t=t.replace(/\b(1[1-9]|20)(\d\d)\b/g,(m,a,b)=>numberWords(+a)+(b==='00'?' hundred':b[0]==='0'?' oh '+ONES[+b]:' '+numberWords(+b)));
  t=t.replace(/(\d+)\.(\d+)/g,(m,a,b)=>numberWords(+a)+' point '+[...b].map(c=>ONES[+c]).join(' '));
  t=t.replace(/\d+/g,m=>m.length<13?numberWords(+m):[...m].map(c=>ONES[+c]).join(' '));
  for(const k in SYMBOL) t=t.split(k).join(SYMBOL[k]); return t;
}
function tokens(text){
  const out=[]; for(const m of expandText(text).matchAll(/([a-z']+)|([.,;:!?()]+)/g)){
    if(m[1]){ let w=m[1]; const s=w.replace(/^'+|'+$/g,''); if(s&&!w.startsWith("'")) w=s; if(s) out.push([w,'']); }
    else if(out.length){ const p=m[2], q=p.includes('?')?'?':p.includes('!')?'!':p.includes('.')?'.':',', l=out[out.length-1]; if(l[1]===''||l[1]===',') l[1]=q; } }
  if(out.length){ const l=out[out.length-1]; if(l[1]===''||l[1]===',') l[1]='.'; } return out;
}
class Letters{ // the small network that guesses unknown words
  constructor(d){ this.abc=d.abc; this.chunks=d.chunks; this.L=d.layers.map(l=>{ const s=atob(l.w.data), W=new Float32Array(s.length); for(let i=0;i<s.length;i++) W[i]=(s.charCodeAt(i)<<24>>24)*l.w.scale; return {W,shape:l.w.shape,b:l.b}; }); }
  guess(word){ const T=word.length; let C=this.abc.length, x=new Float32Array(C*T); for(let j=0;j<T;j++) x[this.abc.indexOf(word[j])*T+j]=1;
    this.L.forEach((l,i)=>{ const y=conv(l.W,l.shape,l.b,x,C,T); if(i<this.L.length-1) for(let k=0;k<y.length;k++){ y[k]=Math.max(y[k],0); if(i) y[k]+=x[k]; } x=y; C=l.shape[0]; });
    const out=[]; for(let j=0;j<T;j++){ let b=0; for(let c=1;c<C;c++) if(x[c*T+j]>x[b*T+j]) b=c; if(this.chunks[b]) out.push(...this.chunks[b].split(' ')); } return out; }
}
function conv(W,[O,I,K],b,x,C,T){ const y=new Float32Array(O*T), h=K>>1; for(let o=0;o<O;o++) for(let t=0;t<T;t++){ let s=b[o]; for(let j=0;j<K;j++){ const u=t+j-h; if(u<0||u>=T) continue; for(let i=0;i<I;i++) s+=W[(o*I+i)*K+j]*x[i*T+u]; } y[o*T+t]=s; } return y; }
class Lexicon{ // words: anything with get(word) -> 'K AE1 T' or undefined
  constructor(words,letters){ this.words=words; this.letters=letters; }
  get(w){ return this.words.get(w); }
  word(w,next){ if(w==='the'&&next&&VOWEL2.has(this.phones(next)[0].slice(0,2))) return ['DH','IY0']; return this.phones(w); }
  phones(w){ const d=x=>this.words.get(x); if(d(w)) return d(w).split(' ');
    if(w.endsWith("'s")&&d(w.slice(0,-2))){ const b=d(w.slice(0,-2)).split(' '), e=b[b.length-1]; return b.concat(['S','Z','SH','ZH','CH','JH'].includes(e)?['AH0','Z']:['P','T','K','F','TH'].includes(e)?['S']:['Z']); }
    for(let k=w.length-3;k>2;k--) if(w.length-k>=3&&d(w.slice(0,k))&&d(w.slice(k))) return d(w.slice(0,k)).split(' ').concat(d(w.slice(k)).split(' '));
    return this.letters.guess(w); }
}
function transcribe(text,lex){ const tk=tokens(text); return tk.map(([w,b],i)=>({word:w,phones:lex.word(w,i+1<tk.length&&!b?tk[i+1][0]:null),brk:b,func:FUNCTION.has(w)})).filter(w=>w.phones.length); }
