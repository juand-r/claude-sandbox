// Quality levels, and the controller that keeps the frame rate by changing the resolution.
import { clamp } from './math.js';

// maxOutput: megapixels of the finished picture; scale: largest and smallest share of it that is really drawn (per side)
export const TIERS = {
  low:    { maxOutput: 1.3, scale: [0.72, 0.42], shadowSize: 1024, citySize: 2048, shadowTaps: 4, ao: [1, 3], near: 90, mid: 1200, trees: 0.5, clouds: 0.5, reflections: 0, probe: 64, cars: 0.5, materials: 256, aniso: 2 },
  medium: { maxOutput: 2.1, scale: [0.80, 0.50], shadowSize: 1536, citySize: 2048, shadowTaps: 6, ao: [1, 4], near: 130, mid: 1600, trees: 0.75, clouds: 0.75, reflections: 1, probe: 96, cars: 0.8, materials: 512, aniso: 4 },
  high:   { maxOutput: 3.7, scale: [0.90, 0.55], shadowSize: 2048, citySize: 4096, shadowTaps: 8, ao: [2, 4], near: 170, mid: 2000, trees: 1, clouds: 1, reflections: 1, probe: 128, cars: 1, materials: 512, aniso: 8 },
  ultra:  { maxOutput: 8.3, scale: [1.00, 0.67], shadowSize: 2048, citySize: 4096, shadowTaps: 12, ao: [2, 6], near: 240, mid: 2600, trees: 1.25, clouds: 1, reflections: 1, probe: 128, cars: 1, materials: 512, aniso: 16 },
};

// First guess from the name of the graphics chip; the controller corrects it afterwards.
export function guessTier(rendererName, cores = 4, touch = false) {
  const r = rendererName;
  if (/SwiftShader|llvmpipe|Basic Render/i.test(r)) return 'low';
  if (touch) return 'low';
  if (/RTX|RX [67]\d{3}|RX 9\d{3}|Radeon Pro|Apple M\d (Max|Ultra)|Arc\(TM\) [AB]\d/i.test(r)) return 'ultra';
  if (/GTX 1[06]|RX 5\d{2,3}|Apple M\d Pro|Apple M[2-9]/i.test(r)) return 'high';
  if (/Apple|Iris|Radeon|Arc/i.test(r)) return 'medium';
  return cores >= 8 ? 'medium' : 'low';
}

// Watches how long frames take and moves the resolution in small steps.
// It looks at the slower half of the last frames, so a single hitch (loading) does not change the picture.
export class ResolutionControl {
  constructor(tier, target = 60) { this.setTier(tier); this.target = target; this.times = []; this.hold = 30; this.fixed = 0; }
  setTier(tier) { [this.max, this.min] = TIERS[tier].scale; this.scale = this.max; }
  frame(ms, gpuMs) {
    if (this.fixed) { this.scale = this.fixed; return; }
    if (ms > 250) return;                                          // the tab was asleep
    this.times.push(gpuMs ?? ms);
    if (this.hold-- > 0 || this.times.length < 20) return;
    const t = this.times.splice(0).sort((a, b) => a - b), slow = t[Math.floor(t.length * 0.7)], budget = 1000 / this.target;
    const before = this.scale;
    if (gpuMs !== undefined ? slow > budget * 0.88 : slow > budget * 1.12) this.scale = clamp(this.scale * clamp(Math.sqrt(budget * 0.8 / slow), 0.8, 0.97), this.min, this.max);
    else if (gpuMs !== undefined ? slow < budget * 0.68 : slow < budget * 1.03 && ++this.good > 4) { this.scale = clamp(this.scale * 1.04, this.min, this.max); this.good = 0; }
    if (this.scale !== before) this.hold = 15;
  }
  good = 0;
}
