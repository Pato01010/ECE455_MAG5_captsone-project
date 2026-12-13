# Switch-off, clamped (netlist)

**File:** `switchoff_clamped.cir` (your original, not modified)
**Author:** Grace Zongo
**Coil:** PROVISIONAL (20 mH / 3 ohm computed, not measured)

## Question it answers
How fast does 1 A fall when the drain is clamped at 200 V? This is the netlist form of the left half of the v1 schematic.

## Circuit
V1 12 V → Rl {12/Ipol − 3} → L1 (20 mH, Rser 3, Cpar 100 pF) → ideal switch S1 to ground. Dz (BV 200 V) clamps the drain to ground. The gate is 0 to 5 V, on for 20 ms. The run is `.tran 0 20.4m 19.95m 50n`.

## Component values and where they came from
These are the same as `non_adiabatic_swtich with flywheel diode.v1-idealswitch.md`.

## What to plot
`I(L1)` and `V(d)` from 19.95 ms to 20.4 ms. Open the file in LTspice with the "All files" filter.

## Expected result
Zero current about 100 µs after the switch opens, with the drain at about 200 V.

## Measured result
LTspice 24.1 batch run, 2026-09-17. Values were read from the raw file.
- Current before switch-off: **0.996 A**.
- Zero crossing: **106.3 µs** after switch-off.
- Peak drain voltage: **200.7 V**.

## What it proves
It confirms the t ≈ L·I/V_clamp estimate (100 µs versus 106 µs simulated; the extra comes from the supply and resistor terms).

## What it does NOT prove
Anything about higher currents, the real TVS, the MOSFET or ringing. See `clamp_current_sweep.md` and `real_tvs_ringdown.md`.

## Known limitations
- `Cpar` sits inside the inductor, so `I(L1)` includes the capacitor current at the edge.
- The save window starts at 19.95 ms, so LTspice's time offset breaks absolute-time `.meas`.
- The clamp has no dynamic resistance.
