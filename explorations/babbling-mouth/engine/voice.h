// Interface of the voice engine. See voice.cpp.
#pragma once
#ifndef LANES
#define LANES 16
#endif
#define FS 24000       // output samples per second
#define FRAME 120      // samples per control frame (5 ms)
#define VT_NV 40       // cells from glottis to lips

// Controls, one vector per frame. The first 11 are positions between 0 and 1.
enum {
  JAW,   // jaw opening
  TBX,   // tongue body, back .. front
  TBY,   // tongue body, low .. high
  TTX,   // tongue tip, back .. front
  TTY,   // tongue tip, low .. high
  TRT,   // tongue root, forward .. pulled back
  LAP,   // lip opening (below about 0.12 the lips are pressed shut)
  LPR,   // lips, tucked in .. protruded (0.26 = neutral)
  VEL,   // soft palate, raised (nose shut below 0.12) .. lowered
  LAR,   // larynx, low .. high
  TCH,   // channel left open when the tip is pressed up (0 = sealed)
  NART,
  GLO=NART, // vocal folds: 0 pressed, 0.3 ready to vibrate, 1 wide open
  F0,       // wanted pitch, Hz
  PLU,      // lung pressure, cm H2O
  NCTL
};

struct Anatomy {
  float pharynx, oral, depth, nose;  // lengths and cross dimensions relative to an adult male
  float fold_len;                    // cm
  float fold_scale;                  // linear size of the folds relative to an adult male
  float f_nat;                       // pitch at neutral tension, Hz
  float palate_dome;                 // extra height under the palate, cm
  float wall;                        // stiffness multiplier of the soft walls
  float tremor;                      // size of the random drift of tension
  float noise;                       // turbulence gain
  float loud;                        // output gain
  float larynx_tube;                 // area multiplier of the narrow tube above the folds
};
struct Pose { float bx,by,rb,tx,ty,rt,rx,ry,rr,jaw,lip,pro,port,larynx,chan,lix,liy,flx,fly,drop; };

static inline float vmax_f(float a,float b){ return a>b?a:b; }
struct VoiceSim;
