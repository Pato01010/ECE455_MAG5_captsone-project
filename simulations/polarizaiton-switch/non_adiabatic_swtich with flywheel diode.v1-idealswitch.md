# Zener clamp vs freewheel diode (ideal-switch version, v1)

**File:** `non_adiabatic_swtich with flywheel diode.v1-idealswitch.asc` (your original, not modified)
**Author:** Grace Zongo
**Coil:** PROVISIONAL (20 mH / 3 ohm computed, not measured)

## Question it answers
The same comparison as the MOSFET version, but with ideal voltage-controlled switches. This separates the physics of the clamp from the behaviour of the switch.

## Circuit
- **Two copies:** V (12 V), Rlim = 12/Ipol − 3, L (20 mH, Rser 3 ohm, Cpar 100 pF) and S (SW model, Ron 0.05 ohm).
- **Left side:** clamp DZ (BV 200 V, IBV 1 mA, Rs 0.5 ohm) from drain to ground.
- **Right side:** freewheel DFW (Is 1n, Rs 0.02 ohm) from drain back to the coil top.
- **Gates:** Vg is 0 to 5 V, on for 20 ms.
- **Saved data:** from 19.9 ms onward.

## Component values and where they came from
| Ref | Value | Source |
|---|---|---|
| V1, V2 | 12 V | Project spec |
| Rlim1, Rlim2 | {12/Ipol − 3} = 9 ohm at Ipol = 1 | Sets 1 A |
| L1, L2 | 20 mH, Rser 3 ohm, Cpar 100 pF | **PROVISIONAL** coil; Cpar is a guess |
| S1, S2 | SW(Ron=0.05 Roff=10Meg Vt=2.5) | Ideal switch |
| Dz | D(BV=200 IBV=1m Rs=0.5) | 200 V clamp |
| Dfw | D(Is=1n Rs=0.02) | Freewheel diode |

## What to plot
- `I(L1)` and `I(L2)` from 19.9 ms to 60 ms.
- Change `Ipol` or the `DZ` BV to sweep, as your notes on the sheet say.

## Expected result
- **Clamp:** about L·I/V = 20 mH × 1 A / 200 V = 100 µs.
- **Freewheel:** about 10 ms.

## Measured result
LTspice 24.1 batch run of a scratch copy, 2026-09-17.

| | Zener | Freewheel |
|---|---|---|
| Current before switch-off | 0.996 A | 0.996 A |
| To zero current | 106.4 µs | not reached in the window (it tails to zero) |
| To 1 % | see note | 12.71 ms |
| Peak drain voltage | 200.7 V | 12.56 V |

Note: because `Cpar` is written inside the inductor, `I(L1)` is the terminal current, and it includes a capacitor-charging spike at the switching edge. Its "1 %" crossing (1.5 µs) is that spike, not the winding current. Use the zero crossing instead. The new files in this folder model the coil capacitance as a separate `C_PAR` for this reason.

## What it proves
It gives the same physics as the MOSFET version, with 106 µs at 1 A. The switch itself adds nothing measurable.

## What it does NOT prove
It says nothing about the real switch, the gate drive, the TVS capacitance or its dynamic resistance, or ringing.

## Known limitations
- The `D2` label sits in the middle of a wire rather than at a wire end, so LTspice does not attach it and the freewheel drain node has no name. It still simulates correctly. This is cosmetic, and the file was left unchanged. See `../VERIFICATION.md`.
- Saving data from 19.9 ms makes LTspice store times relative to that start ("Offset"). `.meas` statements with absolute times then fail, which is why the numbers above were taken from the raw data.
