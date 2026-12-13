# Switch-off adiabaticity: does the switch-off actually leave a signal?

**File:** `bloch_switchoff.py` (numerical; reads the LTspice waveforms from `../polarizaiton-switch`)
**Author:** Grace Zongo
**Coil constant:** 17.3 mT/A, PROVISIONAL (computed by the sensor team, not measured)

## Why this simulation was added
The project requirement "switch off in under 100 µs" is a proxy. The real requirement is that the proton magnetization is left behind, perpendicular to the Earth field, when the polarizing field disappears. `clamp_current_sweep.md` shows that 100 µs is only met at 1 A with a 20 mH coil. This file checks whether that actually matters.

## Question it answers
For a given coil-current waveform I(t), what fraction of the polarized magnetization ends up precessing?
- 1.0 = the full signal.
- 0 = the magnetization followed the field back into alignment with the Earth field, so there is no signal.

## Model
The lossless Bloch equation, dM/dt = γ M × B(t), with:
- B(t) = B_E ẑ + k · I(t) · û.
- B_E = 50 µT and γ/2π = 42.5775 Hz/µT.
- k = 17.3 mT/A.
- û at 90° to the Earth field (best case) or at 45°.

The equation is integrated with exact rotations about the midpoint field. The step keeps the rotation per step ≤ 0.3 rad and the field change per step ≤ 0.2 %. Halving and quartering those limits changes the result by less than 1 part in 10⁷. T1 and T2 (seconds) are ignored because the switch-off takes milliseconds.

**Output:** the fraction of the magnetization perpendicular to the Earth field after the switch-off.

## Inputs and where they came from
| Input | Value | Source |
|---|---|---|
| Coil current waveforms | LTspice raw files | `clamp_current_sweep.asc`, `real_tvs_ringdown.asc`, your `non_adiabatic_swtich with flywheel diode.asc` |
| Idealised ramps | linear, 20 µs – 20 ms | Design curve |
| Idealised exponentials | τ = 10 µs – 10 ms | The freewheel-diode shape |
| k | 17.3 mT/A | Sensor team (**provisional**) |
| B_E | 50 µT | Mid-range Earth field |

## What to plot
- `plots/retained_vs_linear_fall_time.svg`: retained fraction against total fall time, 1–3 A.
- `plots/retained_vs_exponential_tau.svg`: retained fraction against the decay time constant.
- The numbers are in `bloch_results.json`.

## Expected result
The switch-off is non-adiabatic when the field direction turns faster than the protons precess around it. The critical moment is when the polarizing field passes through the Earth-field strength (I ≈ B_E / k ≈ 3 mA). The adiabaticity parameter there is A = (dB/dt) / (γ B_E²):
- **200 V clamp:** dI/dt = V/L = 10 kA/s, so A ≈ **259**. Strongly non-adiabatic, so almost all the signal is kept.
- **Freewheel diode:** at the end of the decay only about 0.7 V drives the current, so A ≈ **0.9**. Borderline: a partial loss.
- **Exponential decay:** dI/dt shrinks with the current itself, so it approaches zero gently and becomes adiabatic once τ is more than about 100 µs.

## Measured result
Numerical run, 2026-09-17.

**Linear ramps** (the fraction retained after a linear fall to zero):

| Total fall time | 20 µs | 200 µs | 470 µs (one Larmor period) | 2 ms | 5 ms | 20 ms |
|---|---|---|---|---|---|---|
| 1 A | 1.000 | 0.997 | 0.992 | 0.970 | 0.927 | 0.746 |
| 2 A | 1.000 | 0.998 | 0.996 | 0.985 | 0.963 | 0.861 |
| 3 A | 1.000 | 0.999 | 0.997 | 0.990 | 0.975 | 0.905 |

**Exponential decays at 2 A:** τ = 10 µs keeps 0.978, 31.6 µs keeps 0.814, 100 µs keeps 0.244, and 316 µs or more keeps 0.002–0.004. That is essentially nothing.

**LTspice clamp sweep** (with the snubber), the fraction retained:

| Clamp | 1 A | 2 A | 3 A |
|---|---|---|---|
| 200 V | 0.934 | 0.933 | 0.933 |
| 274 V | 0.993 | 0.994 | 0.994 |
| 400 V | 0.966 | 0.969 | 0.973 |

**Real 1.5KE200A model:**
- Without the snubber: 0.973 (fields at 90°), 0.811 (fields at 45°).
- With the snubber: 0.934 (90°), 0.869 (45°).
- The values are the same at 1, 2 and 3 A.

**Your original schematic (2.04 A):**
- Zener clamp: **0.9997**.
- Freewheel diode: **0.47**.

**Adiabaticity parameter at the zero crossing:** 259 for a 200 V clamp and 0.91 for a 0.7 V freewheel.

## What it proves
1. **The switch-off is non-adiabatic for every clamped case.** A linear clamp ramp keeps more than 99 % of the magnetization even when the total fall time equals a whole Larmor period, and 93–98 % (depending on the current) at 5 ms. **The "under 100 µs" target is far stricter than the physics needs.** The real requirement is a steep, straight approach to zero current, which any clamp gives.
2. **What costs signal is the slow tail near zero.** Exponential decays lose almost everything once τ exceeds about 100 µs. That is why a freewheel diode is bad, but not quite zero: its final approach is driven by the diode's ~0.7 V, which keeps 47 %.
3. **The LTspice waveforms lose 1–7 %,** not in the main ramp but in the reverse-current overshoot and ring as the drain capacitance discharges through the coil. The amount depends on the clamp voltage, not the current.
4. **Geometry matters more than the switch.** With the polarizing field at 45° to the Earth field, the maximum is sin 45° = 71 %. The sensor team's coil orientation relative to the Earth field sets the amplitude.

## What it does NOT prove
- **That the coil field is uniform.** A real coil has field gradients, so the sample sees a spread of k values and directions; the retained fraction becomes an average. T2* is not modelled.
- **That k = 17.3 mT/A is right.** It is provisional. The adiabaticity parameter scales with k.
- **Low-field behaviour.** At 25 µT the parameter is 4 times larger (better). At 65 µT it is 0.59 times the value here, still more than 150 for a clamp.
- **The effect of eddy currents** in nearby metal or the water container, which would add a slow field tail.

## Known limitations
- Relaxation, diffusion and field inhomogeneity are ignored.
- The field is assumed spatially uniform and the coil current is taken from a lumped-element model.
- The "retained fraction" is the ideal-geometry signal. Multiply by sin(angle) and by the sensor team's filling and orientation factors.
