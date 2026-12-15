# afriCAN Detect It: Draft 4 tuned preamplifier (OPA4227)

ECE 455 Capstone, Fall 2026. Amplifier owner: Yassine Motrib.

This folder is the low-noise, coil-tuned receive amplifier for the proton-precession magnetometer.
It takes the microvolt-level precession signal from the sensing coil (about 2.3 kHz in Madison),
amplifies it about 430,000x (112.6 dB) and shifts it to a 0 to 3.3 V range for the Nucleo ADC.

The final demo on 4 Dec 2026 used the AD8429 evaluation board (gain 9,678) as the receive amplifier.
This board is the next-step amplifier: it adds the coil tuning capacitor (about 28x passive gain) and
band-pass filtering on one 80 x 60 mm PCB.

## Where the files are (paths from the repository root)

| Path | What it is | Open with |
|---|---|---|
| `hardware/design_files/receive_path/updated_amplifier/Draft4_Revised_Preamp.kicad_pro` | KiCad project (saved November 2026 revision). Open this, not the .sch/.pcb directly | KiCad 10.0 |
| same folder: `.kicad_sch`, `.kicad_pcb` | Schematic (OPA4227 quad op-amp, 4 stages, 14 test points) and 2-layer PCB | KiCad |
| same folder: `Amplifier.kicad_sym`, `Testpoints.*`, `*-lib-table` | Project-local libraries. Keep them next to the project | (loaded automatically) |
| `hardware/gerber_files/updated_amplifier_gerber.zip` | Fabrication files, 80 x 60 mm, exported 16 Nov 2026 (KiCad 10.0.6) | Any fab |
| `LTSpice Simulations/updated_amplifier/Draft4_Revised_Preamp.asc` | **Main simulation** of the revised design | LTspice 24 |
| `LTSpice Simulations/updated_amplifier/Draft4_Original_Updated.asc` | Previous version (R2 = 99k, R3 = 1k) for comparison | LTspice |
| `LTSpice Simulations/updated_amplifier/OPAx227.LIB` | TI OPAx227 model. Must stay beside the .asc | |
| `simulations/updated_amplifier/` | ngspice netlists and run scripts, `asc2net.py`, `results/` (summary.csv, AC, noise, transient) | ngspice 42, Python 3 |
| `Media/updated_amplifier/` | Plots, PCB render and KiCad / LTspice screenshots used in the build guide | |

## Circuit in one line per stage

| Stage | Parts | Function | Gain at 2.4 kHz |
|---|---|---|---|
| Coil + tank | L1/R1 = coil model, C1 140 nF to GND | Series resonance at 2.39 kHz (Q about 28) | x28 (29 dB) |
| U1A | R2 9.9k, R3 100, C13 1 nF | Non-inverting preamp, pole at 16 kHz | x100 (40 dB) |
| U1B | C2, R5 3.3k, R4 820, C3/C4 10 nF, R11 68k | Multiple-feedback band-pass, f0 = 2.38 kHz, Q = 5 | x10 (20 dB) |
| U1C | C5 1 uF, R6 1M, R8 15k, R7 1k, C6 100 pF | AC-coupled non-inverting gain | x16 (24 dB) |
| U1D + output | R10/R12 10k divider, R13 10k, C7 1 uF, R9 1k / C8 10 nF | 1.65 V bias buffer, level shift, 16 kHz anti-alias RC | x1 |

Connectors: J1 SIGNAL IN (JST PH 2-pin), J2 EXTERNAL SUPPLIES (JST PH 4-pin: +5 V, -5 V, 3.3 V, GND),
J3 ADC OUT (JST PH 2-pin). Test points: TP1 IN, TP2 S1, TP3 S2, TP4 S3, TP5 BIAS, TP6 ADC, TP7 +5V,
TP8 -5V, TP9 3V3, TP10-13 GND, TP14 GND loop for the scope ground clip.

## How to run the simulation (LTspice)

1. Install LTspice (free, analog.com/ltspice).
2. Open `LTSpice Simulations/updated_amplifier/Draft4_Revised_Preamp.asc`. `OPAx227.LIB` must be in the same folder.
3. Press Run. The file runs `.tran 600m` and `.step param Cfb list 1f 1n` (two traces per probe).
4. Click on nets `stage1`, `stage2`, `stage3`, `ADC_IN` to plot them.
5. Measurements are in View > SPICE Error Log (Ctrl+L): Vmin/Vmax of ADC_IN, VpeakEarly/Mid/Late of stage3.
6. For a Bode plot: change V1 to `AC 1`, replace the `.tran` line with `.ac dec 200 10 1Meg`, rerun.

Expected (LTspice 24.1.10, Cfb = 1 nF): ADC_IN 0.71 V to 2.59 V around 1.65 V; stage3 peak 0.92 / 0.79 / 0.74 V
(early / mid / late windows). AC: peak gain 112.6 dB at 2.399 kHz. Screenshots are in `Media/updated_amplifier/`.

## How to run the simulation (ngspice, no GUI)

```
cd simulations/updated_amplifier
cp spiceinit .spiceinit        # enables PSpice compatibility for the TI model
ngspice -b run_ac_noise.cir    # operating point, AC, noise
ngspice -b run_transient.cir   # 600 ms transient, writes tr_rev.txt
```
`asc2net.py` converts an LTspice .asc to a netlist if you change the schematic.

## How to bring up the board

1. Inspect the bare board, then solder U1 (pin 1 dot), then 0805 passives, then JST connectors and test points.
2. Before connecting anything: check +5 V, -5 V and GND are not shorted (ohmmeter J2 pins).
3. Power from the isolated +/-5 V power board (or a bench supply with current limit 50 mA) and 3.3 V from the Nucleo.
4. Measure against TP10-13 GND: TP7 = +5.00 V, TP8 = -5.00 V, TP9 = 3.30 V, TP5 BIAS = 1.65 V, TP6 ADC = 1.65 V.
5. Disconnect the coil. Inject 10 mVpp at 2.4 kHz through a 10 kOhm / 100 Ohm divider into TP1 (about 100 uVpp).
   From TP1 the gain is about x16,500, so keep the input below about 150 uVpp or the output clips.
6. Check each stage with the scope on TP2, TP3, TP4: about x100, x10, x16.
7. Only then connect J3 to the Nucleo ADC pin.

## Warnings for the next team

* **Retune C1 for the real coil.** The simulation uses 31.6 mH / 16.9 Ohm. The built counter-wound head measured
  38.4 mH / 20.2 Ohm, which puts 140 nF at 2.17 kHz and loses 11 dB at 2.3 kHz. Use about 125 nF
  (e.g. 120 nF + 4.7 nF in parallel) and trim on the bench. f = 1 / (2 pi sqrt(L C)).
* **Use C0G/NP0 or film capacitors for C1, C3, C4.** The tank Q is about 28 (bandwidth 55 Hz). A 10 % X7R
  capacitor moves the peak by about 120 Hz and drifts with temperature.
* **Never connect J1 directly to the coil during polarization.** This board has no input protection.
  Keep the relay board (47 Ohm + clamps + 300 V TVS) in front of it.
* **Protect the ADC.** U1D and the output stage run from +/-5 V, so on overload ADC_IN can go below 0 V or
  above 3.3 V. Add a BAT54S clamp to 3.3 V/GND at J3 before using it with the Nucleo.
* **Slow recovery after the switch-off kick.** C5 1 uF x R6 1 MOhm = 1 s time constant, and the op-amp bias current
  through R6 gives -40 mV DC at stage 3. Consider R6 = 100 kOhm (0.1 s, 1.6 Hz corner).
* **Earlier OPA4227 board (Oct 2026):** supplies read correctly but the 1.65 V mid-rail measured 1.78 V and -2.23 V
  at different times. The likely cause is probing against a ground other than the board's. Always clip the scope to TP14/GND.
* **The .kicad_pcb here is NOT the exact source of the Gerbers.** It is an earlier 35 x 42.5 mm layout; the Gerbers
  have an 80 x 60 mm outline. KiCad DRC (14 Dec 2026) on this .kicad_pcb: 0 violations but **6 unconnected items**:
  U1 pin 10 (ST3_SIGNAL) to C5 and R6, C13 (Cfb) to stage1/PRE_FB, C11 to +5V, C12 to -5V. A copper trace check of
  the Gerbers found every signal net connected, so boards made from the Gerbers are fine.
  Before editing the layout: route those 6 connections, set the Edge.Cuts to 80 x 60 mm, run DRC, re-export.
* **Stale note on the schematic:** the text "C5 connects directly to U1C inverting input" is wrong. The netlist puts
  C5/R6 (ST3_SIGNAL) on U1 pin 10 = +IN C (non-inverting), which matches the LTspice file. Delete that note.
* The 8 "schematic parity" DRC warnings are only a missing 'Dielectric' field on C1-C8; harmless, but filling it
  in (C0G) is a good way to document the capacitor requirement.

## Status (Dec 2026)

The KiCad files are the saved November 2026 revision.
Done: schematic, layout, Gerbers, LTspice + ngspice simulation (AC, noise, transient, tuning).
Not yet in the files: C1 retune for the 38.4 mH head (about 125 nF) and the larger footprints for film capacitors (C1, C3, C4).
Bench history: the old version was built without supply decoupling capacitors. In the generator test it fitted
2,562 Hz to +/- 1.5-1.9 mHz (about 0.04 nT), SNR 2.9-3.8 over shots 2-5. This revision adds C9/C10 (100 nF at U1
pins 4/11) and C11/C12 (10 uF bulk).
First real shot with the old build (shot 3: 3 s polarization, untuned, coil current 0.533 A, no GPS clock):
2472.093 +/- 0.535 Hz -> 58,062.5 +/- 12.6 nT; signal at recording start 2664.6 mV, noise 1356.7 mV rms, SNR 1.96,
decay time 0.093 s; all relay checks passed. NOT yet proven to be protons: about 2,300 Hz (54,000 nT) and a decay
near 1 s were expected. To check, repeat (a) with no polarization (dry), (b) at 1 s vs 3 s polarization (proton
amplitude should grow with polarizing time), (c) with the head moved; protons follow the field, filter ringing does not.
Not yet done: building this revision and measuring it with the real sensor head.
