# Precession signal amplitude estimate

**File:** `signal_estimate.py` (numerical; results in `signal_estimate_results.json`)
**Author:** Grace Zongo
**Inputs:** PROVISIONAL (coil constant 17.3 mT/A, sample geometry)

## Question it answers
How big is the precession EMF at the coil terminals? That number (E0) sets the gain, the noise budget and the ADC range for every other simulation.

## Model
By the principle of reciprocity, the EMF is e0 = ω · (B1/I) · m⊥ · η, where:
- M0 = N γ² ħ² Bp / (4 k T) is the water proton magnetization, with N = 6.69×10²⁸ protons/m³ and T = 293 K.
- Bp = (B1/I) · I_pol, and M(tp) = M0 (1 − e^(−tp/T1)).
- m = M · V_sample.
- η lumps everything a uniform-field model ignores.

## Values and where they came from
| Quantity | Value | Source |
|---|---|---|
| B1/I | 17.3 mT/A | Sensor team (**provisional**, computed) |
| V_sample | 500 mL | Sensor team |
| T1 | 2.5 s | Water in low field, typically 2–3 s |
| T | 293 K | Room temperature |
| η | 0.5 | Assumed (non-uniform field, orientation, fill) |
| I_pol, tp | 1–3 A, 2–4 s | Project spec |
| B_E | 25 / 50 / 65 µT | Project spec |

## What to plot
The table printed by the script. The resulting E0 is used in `precession_signal.asc`.

## Expected result
The project brief says "order of microvolts".

## Measured result
Numerical run, 2026-09-17.
- **Nominal E0:** 4.60 µV peak at 2 A, 3 s, 50 µT, η = 0.5. With a perfectly uniform field (η = 1) it would be 9.20 µV.
- **Polarization gain over the Earth field alone:** Bp / B_E = 692.

E0 (µV peak, η = 0.5):

| I, tp | 25 µT | 50 µT | 65 µT |
|---|---|---|---|
| 1 A, 2 s | 0.91 | 1.81 | 2.36 |
| 1 A, 4 s | 1.31 | 2.63 | 3.41 |
| 2 A, 2 s | 1.81 | 3.62 | 4.71 |
| 2 A, 4 s | 2.63 | 5.25 | 6.83 |
| 3 A, 2 s | 2.72 | 5.44 | 7.07 |
| 3 A, 4 s | 3.94 | 7.88 | 10.24 |

## What it proves
- The EMF spans **0.9–10 µV**, consistent with "order of microvolts" and with the previous teams' estimates.
- **With 120 dB of gain the ADC sees 0.9–10 V**, but the STM32 ADC only accepts ±1.65 V around mid-scale. So the chain must be trimmable. The second-stage gain in `../preamp-and-gain` can be set from 5.5 to 55 (×5 to ×50 total) for exactly this reason.
- Polarizing current and field strength both enter linearly, and a longer polarization gains only about 1.45 times between 2 s and 4 s.

## What it does NOT prove
- **The real amplitude.** η is a guess. The real value depends on the coil geometry, the counter-wound arrangement, and the angle between the coil axis and the Earth field. **Measure the coil's field constant and the first real FID before fixing the gain.**
- **The T1 of the actual water sample** (dissolved oxygen and impurities shorten it).

## Known limitations
- Uniform-field reciprocity model.
- No temperature dependence beyond the Curie law at 293 K.
