// The voice engine in the browser: the same C++ physics as in training, compiled to WebAssembly.
const FS=24000, FRAME=120, FPS=200, NCTL=14, NV=40;
const CTL=['JAW','TBX','TBY','TTX','TTY','TRT','LAP','LPR','VEL','LAR','TCH','GLO','F0','PLU'], IX=Object.fromEntries(CTL.map((n,i)=>[n,i]));
const ANAT=['pharynx','oral','depth','nose','fold_len','fold_scale','f_nat','palate_dome','wall','tremor','noise','loud','larynx_tube'];
const POSE=['bx','by','rb','tx','ty','rt','rx','ry','rr','jaw','lip','pro','port','larynx','chan','lix','liy','flx','fly','drop'];
class Voice{
  constructor(module,anatomy={}){
    const M=Math, e=this.e=new WebAssembly.Instance(module,{env:{sinf:M.sin,cosf:M.cos,expf:M.exp,powf:M.pow,logf:M.log}}).exports;
    this.top=(e.__heap_base.value+63)&~63;
    this.S=this.alloc(e.vt_sizeof()); this.A=this.alloc(64); this.seed=this.alloc(4); this.C=this.alloc(NCTL*4*4000); this.O=this.alloc(FRAME*4*4000);
    this.G=this.alloc(4*(NV*2+1+20)); this.K=this.alloc(4*64); this.setAnatomy(anatomy);
  }
  alloc(n){ const p=this.top; this.top=(this.top+n+63)&~63; const need=this.top-this.e.memory.buffer.byteLength; if(need>0) this.e.memory.grow(Math.ceil(need/65536)); return p; }
  f32(p,n){ return new Float32Array(this.e.memory.buffer,p,n); }
  setAnatomy(a){ this.e.vt_default_anatomy(this.A); const f=this.f32(this.A,ANAT.length); ANAT.forEach((k,i)=>{ if(a[k]!==undefined) f[i]=a[k]; }); this.an=Object.fromEntries(ANAT.map((k,i)=>[k,f[i]]));
    const sh=Math.min(this.an.pharynx*.345,this.an.oral*.42,this.an.nose*.57); this.sub=Math.max(4,Math.ceil(35200/24000/(sh*.86))); }
  start(seed=1){ new Uint32Array(this.e.memory.buffer,this.seed,1)[0]=seed+17; this.e.vt_init(this.S,this.A,this.seed,this.sub); }
  // controls: Float32Array(frames*NCTL) -> audio, a piece at a time
  // look(frame, pressures), if given, is called after every 5 ms with the pressure in each cell
  *speak(ctl,seed=1,look=null){ const F=ctl.length/NCTL, out=new Float32Array(F*FRAME); this.start(seed);
    for(let f=0;f<F;f+=40){ const n=Math.min(40,F-f), step=look?1:n; this.f32(this.C,n*NCTL).set(ctl.subarray(f*NCTL,(f+n)*NCTL));
      for(let g=0;g<n;g+=step){ this.e.vt_block(this.S,this.C+g*NCTL*4,step,this.O); out.set(this.f32(this.O,step*FRAME),(f+g)*FRAME); if(look) look(f+g,this.peek()); } yield {done:(f+n)/F,out}; }
  }
  steer(ctl,n){ this.f32(this.C,NCTL).set(ctl); this.e.vt_steer(this.S,this.C,n,this.O); return this.f32(this.O,n); }
  peek(){ this.e.vt_peek(this.S,this.K); return this.f32(this.K,50); }
  geometry(art){ const g=this.f32(this.G,NV*2+21); this.f32(this.C,NCTL).set(art); const G=this.G; this.e.vt_geometry(this.C,this.A,G,G+NV*4,G+NV*8,G+NV*8+4);
    const v=this.f32(G,NV*2+21), pose=Object.fromEntries(POSE.map((k,i)=>[k,v[NV*2+1+i]]));
    return {A:v.slice(0,NV),dx:v.slice(NV,NV*2),port:v[NV*2],pose,cuts:this.f32(this.e.vt_cut_points(),114*4).slice()}; }
}
