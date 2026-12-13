# Switch-off with a freewheel diode (netlist, failure case)

**File:** `switchoff_freewheel.cir` (your original, not modified)
**Author:** Grace Zongo
**Coil:** PROVISIONAL (20 mH / 3 ohm computed, not measured)

## Question it answers
How slowly does 1 A decay when the coil freewheels through a diode?

## Circuit
The same as `switchoff_clamped.cir`, except the clamp is replaced by Dfw from the drain to the coil top (`d` → `a`). The run is `.tran 0 60m 19.95m 2u`.

## Component values and where they came from
DFW = D(Is=1n Rs=0.02) is a generic silicon diode. Everything else is as in `switchoff_clamped.md`.

## What to plot
`I(L1)` from 19.95 ms to 60 ms.

## Expected result
An exponential decay with τ ≈ L / (3 ohm) ≈ 6.7 ms, stretched at the end by the diode drop. That is about 10 ms from 90 % to 10 %.

## Measured result
LTspice 24.1 batch run, 2026-09-17.
- Current before switch-off: **0.996 A**.
- 90 % → 10 %: **9.18 ms**. This is your "about 9 ms" figure.
- To 1 %: **12.72 ms**.
- Peak drain voltage: **12.56 V**.

## What it proves
The freewheel diode is about 100 times slower than the clamp (12.7 ms to 1 % versus 106 µs to zero), and the switch-off is far longer than one Larmor period.

## What it does NOT prove
That there is no signal at all. The spin-dynamics model (`../switch-off-adiabaticity`) keeps 47 % of the magnetization for the 2 A MOSFET version of this circuit. The real penalty is a smaller signal plus 12–17 ms of coil current that the preamp has to be blanked through.

## Known limitations
- The diode model is generic: the tail depends on the diode's low-current behaviour.
- The switch is ideal.
- The coil is provisional.
