# Zener clamp vs freewheel diode (MOSFET version)

**File:** `non_adiabatic_swtich with flywheel diode.asc` (your original, not modified)
**Author:** Grace Zongo
**Status of the coil values:** PROVISIONAL. The 20 mH / 3 ohm coil is computed, not measured.

## Question it answers
Does a Zener/TVS clamp switch the polarizing current off fast enough, and how much slower is a plain freewheel diode, when both use a real MOSFET (STP8NM60)?

## Circuit
There are two identical copies side by side:

- **Left:** V1 (12 V), R1 (2 ohm), L1 (20 mH with Rser 3 ohm) and M1 (STP8NM60, low side). Dz clamps the drain D1 to ground at BV = 200 V.
- **Right:** V2, R2, L2 and M2, with a freewheel diode Dfw from the drain D2 back to the coil top A2.
- **Gates:** Vg1 and Vg2 drive the gates with a 0 to 12 V pulse, on from 0 to 20 ms.

## Component values and where they came from
| Ref | Value | Source |
|---|---|---|
| V1, V2 | 12 V | Polarization supply (project spec) |
| R1, R2 | 2 ohm | Sets 12 / (2 + 3 + ~0.85) = 2.05 A |
| L1, L2 | 20 mH, Rser 3 ohm | **PROVISIONAL** computed coil |
| M1, M2 | STP8NM60 | Chosen switch (LTspice library VDMOS model) |
| Dz | D(BV=200) | Idealised 200 V clamp (stands for the 1.5KE200A) |
| Dfw | D(Is=1n) | Generic silicon diode |
| Vg1, Vg2 | PULSE(0 12 0 1u 1u 20m 100m) | Ideal gate drive |

## What to plot
- `I(L1)` and `I(L2)` on one pane, from 19.9 ms to 40 ms.
- `V(D1)` and `V(D2)` on a second pane.

## Expected result
- **Zener side:** the current falls roughly linearly at V/L = 200 / 0.02 = 10 kA/s. From 2.05 A that takes about 205 µs, and the drain sits at 200 V.
- **Freewheel side:** the current decays with τ ≈ L / R_loop ≈ 20 mH / 3 ohm ≈ 7 ms, plus the 0.7 V diode drop. That is about 10–20 ms to reach zero, with the drain only about 0.7 V above 12 V.

## Measured result
LTspice 24.1 batch run, 2026-09-17. The waveforms were read from the raw file of a scratch copy; your file is unchanged.

| | Zener (L1) | Freewheel (L2) |
|---|---|---|
| Current before switch-off | 2.044 A | 2.044 A |
| 90 % → 10 % fall | 169 µs | 11.16 ms |
| To 1 % of the current | 210 µs | 16.56 ms |
| To zero | 213 µs | 17.5 ms |
| Peak drain voltage | 200.6 V | 12.56 V |
| Precession signal kept (see `../switch-off-adiabaticity`) | 99.97 % | 47 % |

## What it proves
- **The clamp is about 80 times faster than the freewheel diode**, and its fall time follows t = L·I/V_clamp.
- **The freewheel case is not a total loss.** The spin-dynamics model gives 47 % retained, not zero. It still fails in practice: 6 dB of signal is lost, and the coil keeps conducting for 17 ms, which the preamp blanking would have to wait out.

## What it does NOT prove
- That 213 µs is acceptable. The 100 µs target is exceeded at 2 A. `../switch-off-adiabaticity` shows the real criterion is met anyway.
- Anything about the real 1.5KE200A: its dynamic resistance and capacitance are not in `DZ`.
- Anything about ringing: there is no coil self-capacitance, snubber or MOSFET Coss detail here.

## Known limitations
- `Dz` has no series resistance (the real 1.5KE200A adds about 13.5 ohm, so the clamp rises to 213–240 V) and no capacitance.
- The gate source is ideal, with 1 µs edges and no driver resistance.
- The coil is provisional. There is no eddy-current or core loss.
