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
Two masses per side joined by springs (Ishizaka and Flanagan 1972; the masses here are 0.17 and 0.035 g, theirs 0.125 and
0.025 g). The gap is a wedge, so it closes like a zipper from front to back (after Birkholz, Kröger and Neuschaefer-Rube 2011). Nobody tells the folds when to open: lung pressure pushes, springs
pull, the airflow changes the pressure between them, and they vibrate. Pitch is set by a tension that scales
stiffness up and mass down. A reflex times each cycle and corrects the tension toward the wanted
pitch. Without it the folds vibrate as well, at a pitch up to 20% away from the wanted one. A small random drift is added to the
wanted pitch (0.4% standard deviation).

## Noise
Where a jet leaves a narrow place and its Reynolds number passes a critical value, a small share of
the pressure lost in the jet comes back as noise. The share depends on the place:

| place | share |
|---|---|
| just above the folds (breath) | 0.05 |
| any joint of the tract | 0.022 |
| the two joints at the teeth and lips, fed by all jets behind them (each step forward keeps 55%) | 0.16 |
| the lip opening | 1.9 times 0.022, plus 0.02 of the jets behind it |

The factor 1.9 was set by comparing the loudness of "f" with recordings of people; "f" was 10 dB too weak before. "s", "h" and the
burst of "t" follow from the same table.

A tenth of the flow into the soft walls is radiated through the skin.

## Geometry
The mouth is drawn in profile: jaw hinge, tongue (three circles and their tangents), lips, soft palate, larynx. 38 cells are cut
at three places each; the width of the gap becomes an area through `area = a * gap^b`.
Eleven numbers between 0 and 1 set the posture; three more set the folds, the pitch and the lung pressure.

## Set by hand
Outline of the palate and throat, gap-to-area constants, fold masses and stiffnesses, wall constants, the
noise shares, the pitch reflex and its drift, nose and windpipe areas. None of them was tuned on speech recognition.

## Simplifications
- One dimension: no cross-modes, so detail above 4 to 5 kHz is approximate in an adult. In the giant, who is wider, the limit is lower.
- The two small pockets beside the larynx (piriform recesses) are missing.
- Only the folds and the surface of the walls are tissue. Tongue, jaw, lips and soft palate are outlines without muscles, weight or constant volume.
- Side channels ("l") and the central groove ("s") are one number: the area left open at the tongue tip.
- Air pushed around by the moving tongue and jaw is ignored. In quick closures this flow would be as large as the flow through the folds.
