// A physical voice: lungs, two vibrating vocal folds, a throat-mouth-nose tube with
// soft walls, turbulence noise at narrow places, and sound radiation from lips and nostrils.
//
// One source file, two builds:
//   LANES=16  native, 16 voices at once (vector registers), used for babbling and practice
//   LANES=1   WebAssembly, one voice, used by the interactive page
//
// Units are CGS: cm, g, s; pressure in dyn/cm^2 (1 cm H2O = 980.665), flow in cm^3/s.
// See docs/PHYSICS.md for the equations and where the constants come from.

#include "voice.h"

#ifdef __wasm__
extern "C" { float sinf(float); float cosf(float); float expf(float); float powf(float,float); float logf(float); }
static inline float sqrtf(float x){ return __builtin_sqrtf(x); }
static inline float fabsf(float x){ return __builtin_fabsf(x); }
extern "C" void* memset(void* d,int c,unsigned long n){ unsigned char*p=(unsigned char*)d; while(n--)*p++=(unsigned char)c; return d; }
extern "C" void* memcpy(void* d,const void* s,unsigned long n){ unsigned char*p=(unsigned char*)d; const unsigned char*q=(const unsigned char*)s; while(n--)*p++=*q++; return d; }
#else
#include <math.h>
#include <string.h>
#include <stdlib.h>
#if defined(__SSE__)
#include <xmmintrin.h>
#endif
#endif

// ---------------------------------------------------------------- vector helpers
#if LANES==1
typedef float V; typedef int VI; typedef unsigned VU;
static inline V vload(const float*p){ return *p; }
static inline void vstore(float*p,V a){ *p=a; }
static inline V vsqrt(V a){ return sqrtf(a); }
static inline V tofloat(VI a){ return (float)a; }
static inline float lane(V a,int){ return a; }
static inline void setlane(V&a,int,float x){ a=x; }
#else
typedef float V __attribute__((vector_size(4*LANES)));
typedef int VI __attribute__((vector_size(4*LANES)));
typedef unsigned VU __attribute__((vector_size(4*LANES)));
static inline V vload(const float*p){ V a; memcpy(&a,p,sizeof a); return a; }
static inline void vstore(float*p,V a){ memcpy(p,&a,sizeof a); }
static inline V vsqrt(V a){ V r; for(int i=0;i<LANES;i++) r[i]=sqrtf(a[i]); return r; }
static inline V tofloat(VI a){ return __builtin_convertvector(a,V); }
static inline float lane(V a,int i){ return a[i]; }
static inline void setlane(V&a,int i,float x){ a[i]=x; }
#endif
static inline V splat(float x){ V a; for(int i=0;i<LANES;i++) setlane(a,i,x); return a; }
static inline V vmax(V a,V b){ return a>b?a:b; }
static inline V vmin(V a,V b){ return a<b?a:b; }
static inline V vabs(V a){ return vmax(a,-a); }

// ---------------------------------------------------------------- constants
static const float RHO=1.14e-3f;        // density of warm moist air, g/cm^3
static const float CS=35200.f;          // speed of sound at about 35 C, cm/s
static const float MU=1.86e-4f;         // viscosity, poise
static const float RC2=RHO*CS*CS;
static const float PI=3.14159265f;
static const float CMH2O=980.665f;
static const float A_MIN=2e-4f;         // a closed tract still has this area (numerical floor), cm^2
// sqrt(s) ~ A0 + sum AI s/(s+BI): friction and heat loss at the walls grow with sqrt(frequency)
static const float FA0=10.361f, FA[3]={23.992f,65.372f,418.283f}, FB[3]={1041.5f,9160.2f,115180.f};
static const float THERM=0.4f/RC2*0.48f; // (gamma-1)/(rho c^2) * sqrt(thermal diffusivity)
static const float VISC=4.605e-4f;       // sqrt(rho*mu)

#define NV VT_NV
#define NN 16      // nose cells
#define KS1 7      // where the two pockets open into the nose
#define KS2 3
#define NT 14      // windpipe cells
#define KVEL 21    // the nose joins the tract above this cell
#define NFIR 48
// vocal folds (adult male, neutral tension): masses g, stiffnesses dyn/cm
static const float FM1=0.17f, FM2=0.035f, FK1=80000.f, FK2=8000.f, FKC=25000.f;
// share of the pressure lost in a jet that comes back as noise: breath, bare jet, jet hitting the teeth
static const float HISS=0.05f, JETN=0.022f, TEETH=0.16f, TURB=0.13f;

// ---------------------------------------------------------------- anatomy
extern "C" void vt_default_anatomy(Anatomy*a){
  a->pharynx=1; a->oral=1; a->depth=1; a->nose=1;
  a->fold_len=1.4f; a->fold_scale=1.f; a->f_nat=125.f;
  a->palate_dome=0; a->wall=1.f; a->tremor=1.f; a->noise=1.f; a->loud=1.f; a->larynx_tube=1.f;
}

// ---------------------------------------------------------------- geometry
// Head frame: x forward, y up, origin inside the tongue. Reference size: adult male.
// 40 cells from glottis to lips: 17 pharynx (horizontal cuts), 10 bend (radial cuts),
// 11 front of the mouth (vertical cuts), 2 lips.
static const int NP=17, NB=10, NF=11, NL=2;
static const int SUB=3;                  // cuts per cell
static const float Y_GLOT=-7.2f, X_END=4.62f;
static const float OUTER[][2]={           // back wall of the throat, soft palate (raised), hard palate, teeth
 {-2.75f,-8.6f},{-2.80f,-7.6f},{-2.85f,-6.5f},{-3.15f,-5.2f},{-3.40f,-4.0f},{-3.50f,-2.5f},{-3.50f,-1.0f},{-3.45f,0.2f},
 {-3.25f,1.0f},{-2.90f,1.6f},{-2.20f,2.25f},{-1.20f,2.70f},{-0.30f,2.90f},{0.60f,2.95f},{1.50f,2.85f},
 {2.30f,2.55f},{3.00f,2.10f},{3.50f,1.60f},{3.85f,1.15f},{4.15f,0.95f},{4.35f,0.80f},{4.45f,0.35f},{4.55f,-0.05f},{4.75f,-0.05f}};
static const int NOUT=sizeof(OUTER)/sizeof(OUTER[0]);
static const float TMJX=-5.0f, TMJY=4.2f; // jaw joint
static const float R_BODY=2.0f, R_TIP=0.35f, R_ROOT=1.6f;

#ifdef __wasm__
static float g_pts[(17+10+11)*3][4];     // for drawing: outer and inner end of every cut
extern "C" float* vt_cut_points(){ return &g_pts[0][0]; }
#define KEEP_CUT(I,Q,OUT,IN) { float*g=g_pts[I]; g[0]=(Q).px+(OUT)*(Q).ex; g[1]=(Q).py+(OUT)*(Q).ey; g[2]=(Q).px+(IN)*(Q).ex; g[3]=(Q).py+(IN)*(Q).ey; }
#else
#define KEEP_CUT(I,Q,OUT,IN)
#endif
struct Cut { float px,py,ex,ey,dout,velw; };
static Cut cuts[(17+10+11)*3];
static float cell_dx0[NV];
static bool geom_ready=false;

static float ray_poly(float px,float py,float ex,float ey){ // farthest crossing with the outer outline
  float best=-1e9f;
  for(int i=0;i+1<NOUT;i++){
    float ax=OUTER[i][0],ay=OUTER[i][1],bx=OUTER[i+1][0]-ax,by=OUTER[i+1][1]-ay;
    float det=ex*by-ey*bx; if(fabsf(det)<1e-9f) continue;
    float t=((ax-px)*by-(ay-py)*bx)/det, s=((ax-px)*ey-(ay-py)*ex)/det;
    if(s>=-1e-4f&&s<=1.0001f&&t>best) best=t;
  }
  return best;
}
static void geom_init(){
  int c=0;
  for(int k=0;k<NP+NB+NF;k++) for(int s=0;s<SUB;s++){
    float f=(k+(s+0.5f)/SUB); Cut&q=cuts[c++];
    if(k<NP){ q.px=0; q.py=Y_GLOT*(1.f-f/NP); q.ex=-1; q.ey=0; }
    else if(k<NP+NB){ float th=PI-(f-NP)/NB*(PI/2); q.px=q.py=0; q.ex=cosf(th); q.ey=sinf(th); }
    else { q.px=(f-NP-NB)/NF*X_END; q.py=0; q.ex=0; q.ey=1; }
    q.dout=ray_poly(q.px,q.py,q.ex,q.ey);
    // how far the lowered soft palate hangs into this cut (0..1): strongest over the back of the bend
    float b=(f-NP)/NB; q.velw = (k>=NP-1&&k<NP+NB)? expf(-((b-0.32f)*(b-0.32f))/(2*0.2f*0.2f)) : 0.f;
  }
  for(int k=0;k<NP;k++) cell_dx0[k]=-Y_GLOT/NP;
  for(int k=NP;k<NP+NB;k++) cell_dx0[k]=2.75f*PI/2/NB;
  for(int k=NP+NB;k<NP+NB+NF;k++) cell_dx0[k]=X_END/NF;
  cell_dx0[NV-2]=cell_dx0[NV-1]=0.42f;
  geom_ready=true;
}
static inline float clamp(float x,float a,float b){ return x<a?a:(x>b?b:x); }
static inline float lerp(float a,float b,float t){ return a+(b-a)*t; }

static float ray_circle(const Cut&q,float cx,float cy,float r){
  float dx=cx-q.px, dy=cy-q.py, along=dx*q.ex+dy*q.ey, perp2=dx*dx+dy*dy-along*along;
  return perp2<r*r ? along+sqrtf(r*r-perp2) : -1e9f;
}
struct Tangent { float nx,ny,c, ax,ay,bx,by; bool ok; };
// outer tangent of two circles on the side of (sx,sy)
static Tangent tangent(float x1,float y1,float r1,float x2,float y2,float r2,float sx,float sy){
  Tangent t; float dx=x2-x1,dy=y2-y1,d=sqrtf(dx*dx+dy*dy)+1e-6f; dx/=d; dy/=d;
  float a=(r1-r2)/d; t.ok = a<0.999f&&a>-0.999f; if(!t.ok) return t;
  float h=sqrtf(1-a*a), px=-dy,py=dx; if(px*sx+py*sy<0){ px=-px; py=-py; }
  t.nx=a*dx+h*px; t.ny=a*dy+h*py;
  t.ax=x1+r1*t.nx; t.ay=y1+r1*t.ny; t.bx=x2+r2*t.nx; t.by=y2+r2*t.ny; t.c=t.nx*t.ax+t.ny*t.ay;
  return t;
}
static float ray_tangent(const Cut&q,const Tangent&t){
  if(!t.ok) return -1e9f;
  float den=t.nx*q.ex+t.ny*q.ey; if(den<1e-4f) return -1e9f;
  float s=(t.c-t.nx*q.px-t.ny*q.py)/den, x=q.px+s*q.ex, y=q.py+s*q.ey;
  float dx=t.bx-t.ax,dy=t.by-t.ay, u=((x-t.ax)*dx+(y-t.ay)*dy)/(dx*dx+dy*dy+1e-9f);
  return (u>=0&&u<=1)?s:-1e9f;
}

// articulators (0..1 each) -> area and length of every cell
extern "C" void vt_geometry(const float*art,const Anatomy*an,float*A,float*dx,float*vp,Pose*pose){
  if(!geom_ready) geom_init();
  float a[NART]; for(int i=0;i<NART;i++) a[i]=clamp(art[i],0.f,1.f);
  float jaw=0.21f*a[JAW];
  float bx=lerp(-1.5f,1.4f,a[TBX]), by=lerp(-1.7f,1.15f,a[TBY]);
  float tx=lerp(1.9f,4.75f,a[TTX]), ty=lerp(-1.9f,1.95f,a[TTY]);
  // the tongue stretches only so far: a reaching tip pulls the body along, a close tip is pushed out
  float vx=tx-bx, vy=ty-by, d=sqrtf(vx*vx+vy*vy)+1e-6f; const float LMAX=4.7f,LMIN=2.35f;
  if(d>LMAX){ float e=(d-LMAX)/d; bx+=vx*e; by+=vy*e; }
  if(d<LMIN){ float e=(LMIN-d)/d; tx+=vx*e; ty+=vy*e; }
  float rx=-0.35f+0.45f*(bx+0.1f)-1.6f*(a[TRT]-0.5f), ry=-2.7f+0.25f*by;
  float sj=sinf(jaw), cj=cosf(jaw);
  #define JAWROT(X,Y,OX,OY) { float ux=(X)-TMJX,uy=(Y)-TMJY; OX=TMJX+cj*ux+sj*uy; OY=TMJY-sj*ux+cj*uy; }
  float lix,liy,flx,fly; JAWROT(4.42f,0.02f,lix,liy) JAWROT(3.2f,-1.45f,flx,fly)
  float lip=lerp(-0.25f,1.9f,a[LAP]), pro=lerp(-0.35f,1.f,a[LPR]);
  float port=vmax_f(0.f,a[VEL]-0.12f)*1.1f, larynx=lerp(-0.7f,0.7f,a[LAR]);
  float chan=a[TCH]*a[TCH]*0.45f;
  Tangent bt=tangent(bx,by,R_BODY,tx,ty,R_TIP,0,1), br=tangent(bx,by,R_BODY,rx,ry,R_ROOT,-1,0);
  float dep=an->depth, dep2=dep*dep;
  float drop=0.75f*port/0.97f;
  int c=0; int NCUT=NP+NB+NF;
  for(int k=0;k<NCUT;k++){
    float inv=0;
    for(int s=0;s<SUB;s++){
      const Cut&q=cuts[c++]; float f=k+(s+0.5f)/SUB;
      float in=ray_circle(q,bx,by,R_BODY), t;
      t=ray_circle(q,tx,ty,R_TIP); if(t>in) in=t;
      t=ray_circle(q,rx,ry,R_ROOT); if(t>in) in=t;
      t=ray_tangent(q,bt); if(t>in) in=t;
      t=ray_tangent(q,br); if(t>in) in=t;
      float area;
      if(k<NP){
        float base=1.15f; if(base>in) in=base;          // front wall of the lower throat
        KEEP_CUT(c-1,q,q.dout,in)
        float g=q.dout-in; g=g>0?g:0; area=1.45f*powf(g,1.4f);
        float larynx_area=(k<1?0.50f:k<4?0.42f:0.55f)*an->larynx_tube;       // narrow tube above the folds
        float w=clamp((f-4.6f)/1.1f,0.f,1.f); area=lerp(larynx_area,area,w);
      } else if(k<NP+NB){
        if(-0.6f>in) in=-0.6f;
        KEEP_CUT(c-1,q,q.dout-drop*q.velw,in)
        float g=q.dout-in-drop*q.velw; g=g>0?g:0; area=1.7f*powf(g,1.4f);
      } else {
        float x=q.px, fl=fly;                             // floor of the mouth
        float under=ty-2.2f*(x-tx-0.2f); if(x>tx&&under<ty&&under>fl) fl=under;
        if(fl>in) in=fl;
        KEEP_CUT(c-1,q,q.dout+an->palate_dome,in)
        float g=q.dout-in+an->palate_dome; g=g>0?g:0; area=1.9f*powf(g,1.35f);
        // side or centre channel that stays open when the tip is pressed up
        // (it runs along the blade, from behind the tip to just in front of it)
        float e=x-tx, near= e>0? 1.f-clamp((e-0.65f)/0.4f,0.f,1.f) : 1.f-clamp((-e-1.1f)/0.5f,0.f,1.f);
        if(near>0){ float ch=chan*near; if(area<ch) area=ch; }
        if(x>4.25f){                                      // between the front teeth
          float gap=-0.05f-liy+0.10f; gap=gap>0.10f?gap:0.10f; float ta=3.0f*gap; if(area>ta) area=ta;
        }
      }
      area*=dep2; if(area<A_MIN) area=A_MIN; inv+=1.f/area;
    }
    A[k]=SUB/inv;
    dx[k]=cell_dx0[k]*(k<NP?an->pharynx:an->oral);
  }
  for(int k=0;k<9;k++) dx[k]*=1.f-larynx/(9*cell_dx0[0]);  // raising the larynx shortens the lower throat
  for(int i=0;i<NL;i++){
    float h=lip+(pro<0?(i==1?0.35f*(-pro/0.35f):0.f):0.f); h=h>0?h:0;
    float w=lerp(3.7f,1.25f,clamp(pro,0.f,1.f))*h/(h+0.18f);
    float ar=0.785f*w*h*dep2; A[NCUT+i]=ar>A_MIN?ar:A_MIN;
    dx[NCUT+i]=(0.42f+0.42f*clamp(pro,0.f,1.f))*an->oral;
  }
  *vp=port*dep2;
  if(pose){ float*p=(float*)pose; float v[]={bx,by,R_BODY,tx,ty,R_TIP,rx,ry,R_ROOT,jaw,lip,pro,port,larynx,chan,lix,liy,flx,fly,drop}; for(int i=0;i<20;i++)p[i]=v[i]; }
}

// ---------------------------------------------------------------- the simulation state
struct VoiceSim {
  // anatomy, one value per lane
  Anatomy an[LANES];
  V dep2, noiseg, loud, wallinv, fscale, Lg, fnat, tremor;
  // vocal tract
  V p[NV],u[NV+1],pw[NV],xw[NV];          // cell pressure, face flow, wall velocity, wall displacement
  V zu[NV+1][3], zp[NV][3];               // memory of the sqrt(frequency) losses
  V A[NV],dA[NV],dx[NV],ddx[NV];
  V Cinv[NV],Linv[NV+1],R[NV+1],Kp[NV+1],Km[NV+1],Sv[NV+1],Sth[NV],Sw[NV],Af[NV+1];
  // nose
  V pn[NN],un[NN+1],An[NN],Cn[NN],Ln[NN+1],Rn[NN+1],Svn[NN+1],zun[NN+1][3],Sthn[NN],zpn[NN][3];
  V vp,dvp,uvp,Lvp,Rvp,Kvp;
  V ps1,us1,ps2,us2;                       // two sinuses (resonating pockets beside the nose)
  // windpipe
  V pt[NT],ut[NT+1],At[NT],Ct[NT],Lt[NT+1],Rt[NT+1];
  // lips and nostrils radiation
  V ul,uln,rad_g,rad_R,nrad_g,nrad_ig,nrad_R,nrad_L,skL1,skD1,skC1,skL2,skD2,skC2;
  // quantities refreshed once per output sample
  V D[NV+1], Nk[NV+1], us[NV+1], ugs, Dvp, Dn[NN+1], Dt[NT];
  V q_m1,q_m2,q_k1,q_k2,q_kc,q_d1,q_d2,q_w1,q_w2,q_xa,q_xp,q_id, hissA;
  // folds
  V x1,v1,x2,v2,mom,ug,Ag,logq,xmean,tcross,prevy,f0meas;
  V glo,dglo,f0,df0,pl,dpl;
  // noise
  VU rng; V nz1,nz2, flut1,flut2,drift;
  V fir[NFIR]; int firpos; V uprev; float t;
  int sub; float dt; float h[NFIR];
  bool started; bool open_loop;            // open_loop: glottal flow is prescribed (for acoustic tests)
  V uprescribed;
  int nsample;
};

static inline V rnd(VU&s){ // uniform -1..1, one xorshift per lane
  s^=s<<13; s^=s>>17; s^=s<<5; return tofloat((VI)s)*4.6566129e-10f;
}

static const float NOSE_A[NN]={1.3f,2.1f,2.7f,2.8f,2.3f,1.9f,2.0f,2.3f,2.6f,2.7f,2.5f,2.0f,1.5f,1.1f,1.0f,1.05f};
static const float TRACHEA_A[NT]={14.f,10.f,6.5f,4.2f,3.0f,2.6f,2.5f,2.5f,2.5f,2.5f,2.5f,2.5f,2.3f,1.6f}; // lungs ... below folds

extern "C" int vt_lanes(){ return LANES; }
extern "C" int vt_sizeof(){ return (int)sizeof(VoiceSim); }

static void lane_anatomy(VoiceSim*s,int i,const Anatomy*a){
  s->an[i]=*a;
  setlane(s->dep2,i,a->depth*a->depth); setlane(s->noiseg,i,a->noise); setlane(s->loud,i,a->loud);
  setlane(s->wallinv,i,1.f/a->wall); setlane(s->fscale,i,a->fold_scale); setlane(s->Lg,i,a->fold_len);
  setlane(s->fnat,i,a->f_nat); setlane(s->tremor,i,a->tremor);
}

static void nose_setup(VoiceSim*s){
  V nl; for(int i=0;i<LANES;i++) setlane(nl,i,s->an[i].nose);
  V dxn=splat(11.4f/NN)*nl; float dt=s->dt;
  for(int k=0;k<NN;k++){ s->An[k]=splat(NOSE_A[k])*s->dep2; s->Cn[k]=dt*RC2/(s->An[k]*dxn);
    V S=3.545f*vsqrt(s->An[k])*3.0f; s->Sthn[k]=S*dxn*THERM; }
  for(int k=0;k<NN-1;k++){ s->Ln[k+1]=dt/(0.5f*RHO*dxn*(1.f/s->An[k]+1.f/s->An[k+1]));
    V Af=2.f/(1.f/s->An[k]+1.f/s->An[k+1]); V S=3.545f*vsqrt(Af)*3.0f;
    s->Svn[k+1]=S*dxn/(Af*Af)*VISC; s->Rn[k+1]=splat(0.3f)/s->dep2; }
  V dxt=splat(1.0f)*nl; // windpipe scales like the nose
  for(int k=0;k<NT;k++){ s->At[k]=splat(TRACHEA_A[k])*s->dep2; s->Ct[k]=dt*RC2/(s->At[k]*dxt); }
  for(int k=1;k<NT;k++){ s->Lt[k]=dt/(0.5f*RHO*dxt*(1.f/s->At[k-1]+1.f/s->At[k])); s->Rt[k]=splat(0.6f)/s->At[k]; }
  s->Lt[0]=dt/(0.5f*RHO*dxt/s->At[0]); s->Rt[0]=splat(4.0f)/s->dep2;
  for(int k=0;k<NT;k++) s->Dt[k]=1.f/(1.f+s->Lt[k]*s->Rt[k]);
  for(int k=1;k<NN;k++) s->Dn[k]=1.f/(1.f+s->Ln[k]*s->Rn[k]);
  { V Am=s->An[NN-1], Rr=splat(128.f*RHO*CS/(9*PI*PI))/Am, Lr=splat(8.f*RHO/(3*PI*1.7725f))/vsqrt(Am*0.5f)*0.7f, g=dt*Rr/Lr;
    s->nrad_g=g; s->nrad_ig=1.f/(1.f+g); s->nrad_R=Rr*s->nrad_ig; s->nrad_L=dt/(RHO*0.3f/Am);
    s->Dn[NN]=1.f/(1.f+s->nrad_L*(0.3f+s->nrad_R)); }
  { // two pockets beside the nose: neck inertance and volume, tuned near 500 Hz and 1400 Hz in an adult
    V nd=s->dep2, L1=RHO*0.7f/(0.18f*nd), L2=RHO*0.5f/(0.20f*nd);
    s->skL1=dt/L1; s->skD1=1.f/(1.f+s->skL1*(1.9f/nd)); s->skC1=dt*RC2/(26.f*nd);
    s->skL2=dt/L2; s->skD2=1.f/(1.f+s->skL2*(2.6f/nd)); s->skC2=dt*RC2/(5.2f*nd); }
}

extern "C" void vt_init(VoiceSim*s,const Anatomy*an,const unsigned*seed,int substeps){
  if(!geom_ready) geom_init();
  memset(s,0,sizeof *s);
  s->sub=substeps; s->dt=1.f/(FS*(float)substeps);
  for(int i=0;i<LANES;i++) lane_anatomy(s,i,an+i);
  for(int i=0;i<LANES;i++){ unsigned x=seed?seed[i]:(1234567u+i*7919u); x=x*2654435761u+12345u; if(!x)x=1;
#if LANES==1
    s->rng=x;
#else
    s->rng[i]=x;
#endif
  }
  nose_setup(s);
  // low-pass before going down to the output rate
  float sum=0, fc=0.44f/substeps; for(int i=0;i<NFIR;i++){ float x=i-(NFIR-1)/2.f; float w=0.42f-0.5f*cosf(2*PI*(i+0.5f)/NFIR)+0.08f*cosf(4*PI*(i+0.5f)/NFIR);
    s->h[i]=(x==0?2*fc:sinf(2*PI*fc*x)/(PI*x))*w; sum+=s->h[i]; }
  for(int i=0;i<NFIR;i++) s->h[i]/=sum;
  for(int k=0;k<NV;k++){ s->A[k]=splat(1.f); s->dx[k]=splat(0.42f); }
  s->Ag=splat(0.1f); s->f0=splat(120.f); s->glo=splat(0.3f);
  s->started=false;
}

// coefficients that depend on the present shape; once per output sample
static void coefs(VoiceSim*s){
  const float dt=s->dt; V Ainv[NV];
  for(int k=0;k<NV;k++){
    Ainv[k]=1.f/s->A[k]; s->Cinv[k]=dt*RC2*Ainv[k]/s->dx[k];
    V S=3.545f*vsqrt(s->A[k])*1.35f*s->dx[k]; s->Sw[k]=S*s->wallinv; s->Sth[k]=S*THERM;
  }
  for(int k=0;k<NV-1;k++){
    V a=Ainv[k],b=Ainv[k+1], half=0.5f*(s->dx[k]*a+s->dx[k+1]*b), m=vmax(a,b);
    s->Linv[k+1]=dt/(RHO*half);
    V len=0.5f*(s->dx[k]+s->dx[k+1]);
    s->R[k+1]=48.f*MU*len*m*m*m*splat(0.25f) + 2.f*MU*25.f*len*m*m;
    V d=a-b, K=0.5f*RHO*d*d;                      // pressure lost where a jet meets a wider section
    s->Kp[k+1]= d>0.f?K:splat(0.f); s->Km[k+1]= d>0.f?splat(0.f):K;
    V Af=len/half; s->Af[k+1]=1.f/m; s->Sv[k+1]=3.545f*vsqrt(Af)*1.35f*len/(Af*Af)*VISC;
  }
  V Am=s->A[NV-1];
  s->Linv[NV]=dt/(RHO*0.5f*s->dx[NV-1]*Ainv[NV-1]); s->R[NV]=2.f*MU*25.f*s->dx[NV-1]*Ainv[NV-1]*Ainv[NV-1];
  s->Kp[NV]=0.5f*RHO*Ainv[NV-1]*Ainv[NV-1]; s->Km[NV]=splat(0.f); s->Af[NV]=Am;
  { V Rr=splat(128.f*RHO*CS/(9*PI*PI))/Am, Lr=splat(8.f*RHO/(3*PI*1.7725f))/vsqrt(Am), g=dt*Rr/Lr;
    s->rad_g=g; s->rad_R=Rr*(1.f-g/(1.f+g)); }
  V vp=vmax(s->vp,splat(A_MIN));
  s->Lvp=dt/(RHO*(1.2f/vp+0.3f/s->An[0]+0.5f*s->dx[KVEL]*Ainv[KVEL])); s->Rvp=48.f*MU*1.0f*0.25f/(vp*vp*vp); s->Kvp=0.5f*RHO/(vp*vp);
}

static inline V loss_u(V*z,V u,float dt){ // u filtered by the sqrt(s) approximation
  V y=FA0*u; for(int i=0;i<3;i++){ V e=u-z[i]; y+=FA[i]*e; z[i]+=dt*FB[i]*e; } return y;
}
static inline V softgate(V Re2,float Rc2){ return vmax(1.f-Rc2/(Re2+1.f),splat(0.f)); } // turbulence starts above a critical Reynolds number

// quantities that change slowly compared with one internal step
static void slow(VoiceSim*s){
  const V zero=splat(0.f);
  // --- folds: tension q scales stiffness up and mass down (Ishizaka and Flanagan 1972)
  V l=s->logq, e=1.f+l*(1.f/64.f)*(1.f+l*(1.f/128.f)); e*=e;e*=e;e*=e;e*=e;e*=e;e*=e; V q=e;
  V g=s->glo, sc=s->fscale;                         // glo: 0 pressed .. 0.3 ready to vibrate .. 1 wide open
  V xa=splat(0.004f)+ (g<0.3f? (g-0.3f)*0.20f : zero);
  V xp=xa+0.010f+ (g>0.3f? (g-0.3f)*0.34f : zero);
  s->q_xa=xa*sc; s->q_xp=xp*sc; s->q_id=1.f/(s->q_xp-s->q_xa);
  V sc3=sc*sc*sc/q, skq=sc*q;
  s->q_m1=FM1*sc3; s->q_m2=FM2*sc3; s->q_k1=FK1*skq; s->q_k2=FK2*skq; s->q_kc=FKC*skq; s->q_d1=0.25f*sc; s->q_d2=0.05f*sc;
  s->q_w1=2.f*vsqrt(s->q_m1*s->q_k1); s->q_w2=2.f*vsqrt(s->q_m2*s->q_k2);
  { // breath noise just above the folds
    V Ao=vmax(s->Ag,splat(2e-4f)); s->ugs+=TURB*(s->ug-s->ugs); V u2=s->ugs*s->ugs, Re2=(4.f*RHO*RHO/(MU*MU))*u2/(s->Lg*s->Lg);
    s->hissA=s->noiseg*HISS*softgate(Re2,1.2e6f)*vmin(0.5f*RHO*u2/(Ao*Ao),vmax(s->pl,zero)*(1.3f*CMH2O));
  }
  // --- tract: flow resistance at the present flow, and noise strength at every joint
  V J=zero;                                         // dynamic pressure carried by jets toward the lips
  const float c1=1.273f*RHO*RHO/(MU*MU); const V cap=vmax(s->pl,zero)*(1.3f*CMH2O); // a jet carries no more than what drives it
  for(int k=1;k<NV;k++){
    V u=s->u[k], au=vabs(u), K= u>0.f? s->Kp[k]:s->Km[k];
    s->D[k]=1.f/(1.f+s->Linv[k]*(s->R[k]+K*au));
    s->us[k]+=TURB*(u-s->us[k]); u=s->us[k];         // turbulence needs a moment to build up
    V u2=u*u, Re2=u2*c1/s->Af[k], lost=vmin((u>0.f? s->Kp[k]:s->Km[k])*u2,cap)*softgate(Re2,3.2e6f);
    J=vmin(J*0.55f+lost,cap);
    V ob = (k==NV-3||k==NV-2)? TEETH*J : JETN*lost;  // teeth and lips stand in the way of the jet
    s->Nk[k]=s->noiseg*ob;
  }
  s->Nk[1]+=zero;
  { V Am=s->A[NV-1]; s->us[NV]+=TURB*(s->u[NV]-s->us[NV]); V u=s->us[NV], u2=u*u, K=u>0.f?s->Kp[NV]:zero;
    s->Nk[NV]=s->noiseg*(1.9f*JETN*vmin(K*u2,cap)*softgate(u2*c1/Am,3.2e6f)+0.02f*J); }
  s->Dvp=1.f/(1.f+s->Lvp*(s->Rvp+s->Kvp*vabs(s->uvp)));
}

static void substep(VoiceSim*s,V n_g,V n_t){
  const float dt=s->dt; const V zero=splat(0.f), one=splat(1.f);
  // ---- windpipe
  s->ut[0]=(s->ut[0]+s->Lt[0]*(s->pl*CMH2O-s->pt[0]))*s->Dt[0];
  for(int k=1;k<NT;k++) s->ut[k]=(s->ut[k]+s->Lt[k]*(s->pt[k-1]-s->pt[k]))*s->Dt[k];
  V hiss=zero;
  // ---- vocal folds
  V Psub=s->pt[NT-1], Psup=s->p[0];
  if(!s->open_loop){
    const V Lg=s->Lg, id=s->q_id;
    V xa1=s->x1+s->q_xa, xb1=s->x1+s->q_xp, xa2=s->x2+s->q_xa, xb2=s->x2+s->q_xp;
    // The gap is a wedge: half-width xa in front, xb at the back. It closes like a zipper.
    #define WEDGE(xa,xb,ar,cl,de) V ar,cl,de; { VI op=xa>0.f, sh=xb<0.f; \
      ar= op? xa+xb : (sh? zero : xb*xb*id); cl= op? zero : (sh? one : -xa*id); de= op? zero : (sh? -0.5f*(xa+xb) : 0.5f*xa*xa*id); }
    WEDGE(xa1,xb1,a1,c1,h1) WEDGE(xa2,xb2,a2,c2,h2)
    a1*=Lg; a2*=Lg; V Amin=vmin(a1,a2);
    V a1c=vmax(a1,splat(2e-4f)), a2c=vmax(a2,splat(2e-4f)), i1=1.f/a1c, i2=1.f/a2c, im=vmax(i1,i2);
    V r=Amin*i1, Pb=Psub-(Psub-Psup)*r*r;
    V P1=c1*Psub+(1.f-c1)*Pb, up=vmax(c2-c1,zero), P2=up*Psub+(1.f-up)*Psup;
    V r1=s->q_w1*(0.10f+0.9f*c1), r2=s->q_w2*(0.60f+0.9f*c2);
    const float eta=100.f;
    V f1=-s->q_k1*(s->x1*(1.f+eta*s->x1*s->x1)-3.f*h1*(1.f+500.f*h1*h1))-s->q_kc*(s->x1-s->x2)+Lg*s->q_d1*P1;
    V f2=-s->q_k2*(s->x2*(1.f+eta*s->x2*s->x2)-3.f*h2*(1.f+500.f*h2*h2))-s->q_kc*(s->x2-s->x1)+Lg*s->q_d2*P2;
    s->v1=(s->v1*s->q_m1+dt*f1)/(s->q_m1+dt*r1); s->v2=(s->v2*s->q_m2+dt*f2)/(s->q_m2+dt*r2);
    s->x1+=dt*s->v1; s->x2+=dt*s->v2; s->Ag=Amin;
    // flow through the gap: inertia, friction, and the energy lost in the jet
    V L=RHO*(s->q_d1*i1+s->q_d2*i2)+0.5f*RHO*(1.f/s->At[NT-1]+s->dx[0]/s->A[0]);
    V Rg=12.f*MU*Lg*Lg*(s->q_d1*i1*i1*i1+s->q_d2*i2*i2*i2);
    V Kg=(0.5f*RHO*1.25f)*im*im;
    V num=s->mom+dt*(Psub-Psup), Bd=L+dt*Rg, disc=vsqrt(Bd*Bd+(4.f*dt)*Kg*vabs(num));
    s->ug=2.f*num/(Bd+disc); s->mom=L*s->ug;
    hiss=n_g*s->hissA;
  } else s->ug=s->uprescribed;
  // ---- vocal tract flows
  s->u[0]=s->ug;
  for(int k=1;k<NV;k++){
    V u=s->u[k], vis=s->Sv[k]*loss_u(s->zu[k],u,dt), src=n_t*s->Nk[k]; if(k==1) src+=hiss;
    s->u[k]=(u+s->Linv[k]*(s->p[k-1]-s->p[k]-vis+src))*s->D[k];
  }
  { // lips: half a cell, jet loss, radiation load (resistance beside inertance)
    int k=NV; V u=s->u[k], K=u>0.f?s->Kp[k]:zero, g=s->rad_g, Reff=s->rad_R;
    V unew=(u+s->Linv[k]*(s->p[NV-1]+n_t*s->Nk[k]+Reff*s->ul))/(1.f+s->Linv[k]*(s->R[k]+K*vabs(u)+Reff));
    s->ul=(s->ul+g*unew)/(1.f+g); s->u[k]=unew;
  }
  // ---- port to the nose, nose, pockets
  s->uvp=(s->uvp+s->Lvp*(s->p[KVEL]-s->pn[0]))*s->Dvp; s->uvp = s->vp>3e-4f ? s->uvp : zero;
  for(int k=1;k<NN;k++){ V u=s->un[k], vis=s->Svn[k]*loss_u(s->zun[k],u,dt);
    s->un[k]=(u+s->Ln[k]*(s->pn[k-1]-s->pn[k]-vis))*s->Dn[k]; }
  { V g=s->nrad_g, Reff=s->nrad_R, Li=s->nrad_L;
    V unew=(s->un[NN]+Li*(s->pn[NN-1]+Reff*s->uln))*s->Dn[NN];
    s->uln=(s->uln+g*unew)*s->nrad_ig; s->un[NN]=unew; }
  s->us1=(s->us1+s->skL1*(s->pn[KS1]-s->ps1))*s->skD1; s->ps1+=s->skC1*s->us1;
  s->us2=(s->us2+s->skL2*(s->pn[KS2]-s->ps2))*s->skD2; s->ps2+=s->skC2*s->us2;
  // ---- pressures
  for(int k=0;k<NT-1;k++) s->pt[k]+=s->Ct[k]*(s->ut[k]-s->ut[k+1]);
  s->pt[NT-1]+=s->Ct[NT-1]*(s->ut[NT-1]-s->ug);
  V uskin=zero;
  const float mw=2.1f, bw=800.f, kw=84500.f;        // wall mass, damping, stiffness per cm^2: measured values for a relaxed cheek (Ishizaka et al., in Birkholz 2005, table 3.1)
  const float wa=dt/mw, wd=1.f/(1.f+dt*bw/mw);
  for(int k=0;k<NV;k++){
    V uw=s->Sw[k]*s->pw[k], heat=s->Sth[k]*loss_u(s->zp[k],s->p[k],dt);
    V net=s->u[k]-s->u[k+1]-uw-heat; if(k==KVEL) net-=s->uvp;
    V p=s->p[k]+s->Cinv[k]*net; s->p[k]=p;
    s->pw[k]=(s->pw[k]+wa*(p-kw*s->xw[k]))*wd; s->xw[k]+=dt*s->pw[k];
    uskin+=uw;
  }
  for(int k=0;k<NN;k++){ V heat=s->Sthn[k]*loss_u(s->zpn[k],s->pn[k],dt);
    V net=(k==0?s->uvp:s->un[k])-s->un[k+1]-heat; if(k==KS1) net-=s->us1; if(k==KS2) net-=s->us2;
    s->pn[k]+=s->Cn[k]*net; }
  // ---- what leaves the body: lips, nostrils, and a little through the skin
  s->fir[s->firpos]=s->u[NV]+s->un[NN]+0.10f*uskin; s->firpos=s->firpos+1==NFIR?0:s->firpos+1;
}

// pitch reflex: time each cycle, nudge the tension toward the wanted pitch
static void reflex(VoiceSim*s){
  const float dts=1.f/FS;
  s->xmean+=(s->x1-s->xmean)*(90.f*dts); V y=s->x1-s->xmean;
  for(int l=0;l<LANES;l++){
    float a=lane(s->prevy,l), b=lane(y,l), t=lane(s->tcross,l)+dts;
    if(a<=0&&b>0){ float fr=a/(a-b-1e-12f), T=t-dts*(1-fr), f=1.f/(T>1e-4f?T:1e-4f), rel=f/lane(s->f0,l);
      if(rel>0.45f&&rel<2.2f){ float e=(rel-1.f)/(0.5f*(rel+1.f)); e=clamp(e,-0.4f,0.4f);
        setlane(s->logq,l,clamp(lane(s->logq,l)-0.22f*e,-1.6f,1.9f)); setlane(s->f0meas,l,f); }
      t=dts*(1-fr); }
    setlane(s->tcross,l,t);
  }
  s->prevy=y;
}

// run n output samples with the present per-sample slopes
static void run(VoiceSim*s,int n,float*const*out){
  const float dts=1.f/FS, dt=s->dt;
  float lpf=1.f-expf(-2*PI*7000.f*dt);
  for(int i=0;i<n;i++){
    for(int k=0;k<NV;k++){ s->A[k]+=s->dA[k]; s->dx[k]+=s->ddx[k]; }
    s->vp+=s->dvp; s->glo+=s->dglo; s->f0+=s->df0; s->pl+=s->dpl;
    if((s->nsample&31)==0){ // living tissue is never perfectly still: slow random drift of tension
      V w=rnd(s->rng), w2=rnd(s->rng);
      s->flut1+=(w-s->flut1)*0.03f; s->flut2+=(w2-s->flut2)*0.006f;
      s->drift=s->tremor*(0.045f*s->flut1+0.09f*s->flut2);
    }
    coefs(s); 
    if(!s->open_loop){ V save=s->f0; s->f0=save*(1.f+s->drift); slow(s);
      for(int m=0;m<s->sub;m++){
        V w1=rnd(s->rng)+rnd(s->rng), w2=rnd(s->rng)+rnd(s->rng);
        s->nz1+=lpf*(w1*2.2f-s->nz1); s->nz2+=lpf*(w2*2.2f-s->nz2);
        substep(s,s->nz1,s->nz2);
      }
      reflex(s); s->f0=save;
    } else { slow(s); for(int m=0;m<s->sub;m++) substep(s,splat(0.f),splat(0.f)); }
    V U=splat(0.f); int pos=s->firpos; for(int j=0;j<NFIR;j++){ U+=s->h[j]*s->fir[pos]; pos=pos+1==NFIR?0:pos+1; }
    V pr=(U-s->uprev)*(RHO/(4*PI*30.f)*FS); s->uprev=U;   // sound pressure 30 cm away
    if(out) for(int l=0;l<LANES;l++) out[l][i]=lane(pr,l)*0.02f*s->an[l].loud;
    s->nsample++; s->t+=dts;
  }
}

static void set_targets(VoiceSim*s,const float*const*ctl,int n,bool jump){ // move to these controls over n samples
  float A[NV],dx[NV],vp; V tA[NV],tdx[NV],tvp,tg,tf,tp;
  for(int l=0;l<LANES;l++){
    vt_geometry(ctl[l],&s->an[l],A,dx,&vp,0);
    for(int k=0;k<NV;k++){ setlane(tA[k],l,A[k]); setlane(tdx[k],l,dx[k]); }
    setlane(tvp,l,vp); setlane(tg,l,ctl[l][GLO]); setlane(tf,l,ctl[l][F0]>20.f?ctl[l][F0]:20.f); setlane(tp,l,ctl[l][PLU]);
  }
  float inv=1.f/n;
  if(jump){
    for(int k=0;k<NV;k++){ s->A[k]=tA[k]; s->dx[k]=tdx[k]; s->dA[k]=s->ddx[k]=splat(0.f); }
    s->vp=tvp; s->glo=tg; s->f0=tf; s->pl=tp; s->dvp=s->dglo=s->df0=s->dpl=splat(0.f);
    for(int l=0;l<LANES;l++) setlane(s->logq,l,logf(lane(tf,l)/lane(s->fnat,l)));
  } else {
    for(int k=0;k<NV;k++){ s->dA[k]=(tA[k]-s->A[k])*inv; s->ddx[k]=(tdx[k]-s->dx[k])*inv; }
    s->dvp=(tvp-s->vp)*inv; s->dglo=(tg-s->glo)*inv; s->dpl=(tp-s->pl)*inv;
    s->df0=(tf-s->f0)*inv;
    // feed-forward: the tension follows the planned pitch, the reflex only corrects the rest
    for(int l=0;l<LANES;l++) setlane(s->logq,l,lane(s->logq,l)+logf(lane(tf,l)/lane(s->f0,l)));
  }
}

// controls: [LANES][frames][NCTL], one frame every FRAME samples. audio: [LANES][frames*FRAME]
extern "C" void vt_block(VoiceSim*s,const float*ctl,int frames,float*audio){
#if defined(__SSE__)
  _mm_setcsr(_mm_getcsr()|0x8040);
#endif
  const float*c[LANES]; float*o[LANES];
  for(int f=0;f<frames;f++){
    for(int l=0;l<LANES;l++){ c[l]=ctl+((long)l*frames+f)*NCTL; o[l]=audio+((long)l*frames+f)*FRAME; }
    if(!s->started){ set_targets(s,c,FRAME,true); s->started=true; }
    else set_targets(s,c,FRAME,false);
    run(s,FRAME,o);
  }
}

#if LANES==1
// a look inside: [0..39] pressure in each cell, then gap area, flow through the gap, pitch, fold positions, lip flow, nose flow
extern "C" void vt_peek(VoiceSim*s,float*o){ for(int k=0;k<NV;k++) o[k]=s->p[k]; o[40]=s->Ag;o[41]=s->ug;o[42]=s->f0meas;o[43]=s->x1;o[44]=s->x2;o[45]=s->u[NV];o[46]=s->un[NN];o[47]=s->q_xa;o[48]=s->q_xp;o[49]=s->pt[NT-1]; }
// n samples toward one control vector (for playing the mouth by hand)
extern "C" void vt_steer(VoiceSim*s,const float*ctl,int n,float*audio){ const float*c[1]={ctl}; float*o[1]={audio};
  if(!s->started){ set_targets(s,c,n,true); s->started=true; } else set_targets(s,c,n,false); run(s,n,o); }
#endif

#ifndef __wasm__
extern "C" VoiceSim* vt_new(const Anatomy*an,const unsigned*seed,int sub){
  void*m=0; if(posix_memalign(&m,64,sizeof(VoiceSim))) return 0; vt_init((VoiceSim*)m,an,seed,sub); return (VoiceSim*)m; }
extern "C" void vt_free(VoiceSim*s){ free(s); }
extern "C" void vt_synth(const Anatomy*an,const unsigned*seed,int sub,const float*ctl,int frames,float*audio){
  VoiceSim*s=vt_new(an,seed,sub); vt_block(s,ctl,frames,audio); vt_free(s); }

// acoustic test: a flow impulse at the glottis, shapes given directly; returns lip+nose flow.
// A, dx: [LANES][NV]; vp: [LANES]; Uout: [LANES][n]
extern "C" void vt_impulse(const float*A,const float*dx,const float*vp,int sub,int n,float*Uout,int walls){
  Anatomy an[LANES]; for(int l=0;l<LANES;l++){ vt_default_anatomy(an+l); an[l].wall= walls?1.f:1e9f; }
  VoiceSim*s=vt_new(an,0,sub); s->open_loop=true;
  for(int l=0;l<LANES;l++){ for(int k=0;k<NV;k++){ setlane(s->A[k],l,A[l*NV+k]); setlane(s->dx[k],l,dx[l*NV+k]); } setlane(s->vp,l,vp[l]); }
  s->pl=splat(0.f);
  for(int i=0;i<n;i++){ coefs(s); slow(s);
    for(int m=0;m<sub;m++){ s->uprescribed=splat((i==0)?1.f:0.f); substep(s,splat(0.f),splat(0.f)); }
    V U=splat(0.f); int pos=s->firpos; for(int j=0;j<NFIR;j++){ U+=s->h[j]*s->fir[pos]; pos=pos+1==NFIR?0:pos+1; }
    for(int l=0;l<LANES;l++) Uout[(long)l*n+i]=lane(U,l);
  }
  vt_free(s);
}
// trace of internal signals of lane 0: glottal area, glottal flow, subglottal pressure, pressure behind the lips, measured pitch
extern "C" void vt_trace(const Anatomy*an,const unsigned*seed,int sub,const float*ctl,int frames,float*tr){
  VoiceSim*s=vt_new(an,seed,sub); float tmp[LANES]; float*o[LANES]; for(int l=0;l<LANES;l++) o[l]=tmp+l;
  const float*c[LANES];
  for(int f=0;f<frames;f++){ for(int l=0;l<LANES;l++) c[l]=ctl+((long)l*frames+f)*NCTL;
    set_targets(s,c,FRAME,f==0);
    for(int i=0;i<FRAME;i++){ run(s,1,o); float*t=tr+((long)f*FRAME+i)*8;
      t[0]=tmp[0]; t[1]=lane(s->Ag,0); t[2]=lane(s->ug,0); t[3]=lane(s->pt[NT-1],0)/CMH2O; t[4]=lane(s->p[25],0)/CMH2O; t[5]=lane(s->f0meas,0); t[6]=lane(s->logq,0); t[7]=lane(s->x1,0); }
  }
  vt_free(s);
}
#endif
