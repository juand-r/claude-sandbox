# The physics of the voice engine

Everything is in `engine/voice.cpp`. Units are centimetres, grams and seconds.

## Air in a tube
The tract from the vocal folds to the lips is 40 short cells (about 4 mm each). Each cell stores the
pressure of its air, each border between cells stores the flow. Two laws update them, 120,000 times a
second for an adult:

- Flow speeds up when pressure differs across a border: `L du/dt = p_left - p_right - losses`.
- Pressure rises when more air enters a cell than leaves: `C dp/dt = u_in - u_out - wall motion - heat loss`.

`L = density * length / area`, `C = area * length / (density * c^2)`. This is the standard staggered-grid
scheme for sound in a narrow tube. It assumes plane waves, which holds to roughly 5 kHz in an adult
and is a simplification above that.

Losses:
- friction and heat at the walls, which grow with the square root of frequency (fitted with three
  first-order filters, largest error 6% between 80 Hz and 9 kHz);
- viscous resistance of narrow slits;
- pressure lost when a jet leaves a narrow place, `density/2 * u^2 * (1/a1 - 1/a2)^2` (Borda-Carnot);
- soft walls: each cell pushes a mass on a damped spring (2.1 g, 800 g/s and 84,500 dyn/cm per square centimetre, the values
  measured on a relaxed cheek, as tabulated in Birkholz 2005, table 3.1, after Ishizaka and others). This is what lets the folds keep vibrating
  for a moment while the lips are shut in "b".

A nose with two side pockets joins behind the soft palate, a windpipe continues below the folds, and the
lips and nostrils radiate into open air (resistance beside inertance). The microphone is 30 cm away.

## Vocal folds
Two masses per side joined by springs (Ishizaka and Flanagan 1972). The gap is a wedge, so it closes like
a zipper from front to back. Nobody tells the folds when to open: lung pressure pushes, springs
pull, the airflow changes the pressure between them, and they vibrate. Pitch is set by a tension that scales
stiffness up and mass down. A reflex times each cycle and corrects the tension toward the wanted
pitch.

## Noise
Where a jet leaves a narrow place and its Reynolds number passes a critical value, a small share of
the pressure lost in the jet comes back as noise. The share is larger where the jet strikes the teeth. "s",
"f", "h" and the burst of "t" come from this one rule.

## Geometry
The mouth is drawn in profile: jaw hinge, tongue (three circles and their tangents), lips, soft palate, larynx. 38 cells are cut
at three places each; the width of the gap becomes an area through `area = a * gap^b`.
Eleven numbers between 0 and 1 set the posture; three more set the folds, the pitch and the lung pressure.

## Set by hand
Outline of the palate and throat, gap-to-area constants, fold masses and stiffnesses, wall constants, the three
noise shares, nose and windpipe areas. None of them was tuned on speech recognition.

## Simplifications
- One dimension: no cross-modes, so detail above about 5 kHz is approximate.
- Side channels ("l") and the central groove ("s") are one number: the area left open at the tongue tip.
- Air pushed around by the moving tongue itself is ignored.
