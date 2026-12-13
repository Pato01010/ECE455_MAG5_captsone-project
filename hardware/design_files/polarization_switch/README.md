# Polarization switch board, Rev E (2026-10-14): the 80 x 60 stack

**Author:** Grace Zongo
**Tool:** KiCad 10.0.6, LTspice 24.1
**Board:** 80 x 60 mm, 1 mm corner radius, 2 layers, 1.6 mm: **Patrick Muyenzi's power-board outline**, with his
four M3 holes (4 mm in from each edge, a 72 x 52 mm pattern). On the sheet the outline sits where his does
(100..180 x 60..120 mm), so the boards overlay in KiCad.
**Built from:** rev D (an earlier revision, not in this repository) (2026-10-13; moved into `obselete/` by Grace on 2026-10-15). That folder and every other folder are unchanged.

> The KiCad files in this folder are the source (HANDOFF rule 14). Edit them in KiCad through the
> `.kicad_pro` (trap 90), and do not run anything in `../../tools/` against them. KiCad creates a
> `.kicad_prl` the first time the project is opened; that is normal.

**What Rev E is.** Grace, 2026-10-14: Patrick's power board (`Downloads/MEJ2D1209SC converter`: an isolated
MEJ2D1209SC with LT3045 / LT3094 regulators, +/-5 V out) replaces her power board, and her boards take its
dimensions and hole positions "for modularity". This board keeps **rev D's circuit exactly** (surface-mount,
1206 or larger, every part sold singly at Digi-Key) and adds one part:

| Change | Rev D | Rev E | Why |
|---|---|---|---|
| Outline | 93.2 x 58 mm, holes 5 mm in | **80 x 60 mm, holes 4 mm in**, 1 mm corners | Patrick's board |
| **J3 (new)** | 12 V arrived through the bus (J1 pins 1/3) from the power board | **12 V IN terminal** (Phoenix MKDS 1,5/2-5,08, the same part as J2), pin 1 +12V, pin 2 GND, on the left edge beside Patrick's J1 | Patrick's board takes 12 V in but gives none out, so the battery now feeds this board directly. Rev C's J3 (the fuse terminal) became F1 in rev D; the reference is reused |
| J1 (bus) pins 1/3 | 12 V in, 1.3 A | **12 V out**, up the stack to the acquisition board's 5 V buck for the Nucleo (about 0.1 A) | |
| J1 position | 7 mm in from the right edge | **x 62 mm** (courtyard centre), on all three boards | At 80 mm wide the Nucleo covers the old spot on the acquisition board |
| J1 pin 19 | N5_SHDN (not used here) | spare | Patrick's -5 V has no enable |

**The stack, bottom to top:** Patrick's board, this board, the analog front end, the acquisition board (Nucleo on
top). Patrick's board has no bus header, so it goes at the bottom, wired by its terminals. Wire the battery to J3
here and to Patrick's J1 separately; his board has its own 0.5 A PTC.

Part names are KiCad references. The simulation keeps the circuit names of the Rev B/C/D simulation (HANDOFF 5.5).


## The board

![Rev E, top](polarization_switch_rev_E_3D.png)

**How it was made.** Placed and routed again from the rev E netlist with the project's placer and router, run as
**copies in the session scratchpad** with three rev E additions: the 80 x 60 outline with 1 mm corners, a
copper keep-out round each hole (the 7 mm washer circle), and two-sided placement (not used on this board). The
constraints are rev D's: the gate loop together, R9 at Q2's source with U2 at R9 (the Kelvin pair), every DRAIN
part in one patch, the 222 V parts at least 12 mm from the sense amplifier and 15 mm from the bus. J3 and J2
leave by the left edge. 28 placement seeds gave 10 legal placements. All were routed, most with two routing
orders, and this is the only one that routed completely with no violation and clear washer circles.

**What is where:** J3 (12 V in) and C1 at the upper left, J2 (coil) at the lower left with C7, R10, D1, D4.
Q2 (TO-263) in the middle with D5, D3, TP2, R11 and R4/C2 round it; U1 and J4 above it; R9, U2, R8, C3, C5 to its
right; K1 with Q1, R3, R5, C8, D2, F2 and R12 below, near the bus.

**Measured on the finished board** (track length, vias):

| Net | Rev E | Rev D |
|---|---|---|
| Net-(Q2-G) (the gate) | 22.8 mm, 6 vias | 11.6 mm, 0 |
| Net-(J4-Pin_1) / Net-(J4-Pin_2) (U1 to J4 to R6) | 7.7 / 1.6 mm, 0 | 7.9 / 1.7 mm, 0 |
| ISNS_P / ISNS_N (Kelvin pair) | 3.7 / 7.0 mm, 0 | 3.6 / 6.9 mm, 0 |
| DRAIN (222 V) | 21.2 mm, 0 | 23.3 mm, 0 |
| COIL_N | 21.5 mm, 0 | 27.1 mm, 2 |
| Net-(Q2-S) (source to R9, R7, TP3) | 77.9 mm, 5 vias | 33.0 mm, 3 |
| COIL_P | 35.2 mm, 3 | 58.3 mm, 0 |
| +12V | 173 mm, 10 vias | 179 mm, 4 |

The board is DRC-clean, but two things are worse than rev D: the gate run and the source run. Neither matters
electrically. R6 (47 ohm) sets the gate's speed, and 23 mm of track adds a nanosecond of L/R. The 78 mm source
run adds about 20 mOhm in series with an 8 ohm coil (0.25 %), and R9's Kelvin sense does not see it. Two 2 mm
diagonals cross the middle, as on rev D. Tidy them by hand if you prefer. In all: 287 segments, 34 signal vias,
80 ground vias (pour stitching, and one beside each surface GND pad).

### Net classes and rules (unchanged from rev D)

| Class | Nets | Track | Clearance |
|---|---|---|---|
| `HV` | DRAIN, COIL_N, SNUB | 2.0 mm | 1.25 mm |
| `PWR3A` | +12V, V12_SW, COIL_P, Net-(Q2-S) | 2.0 mm | 0.5 mm |
| `GATE` | Net-(Q2-G), Net-(J4-Pin_1), Net-(J4-Pin_2) | 1.0 mm | 0.4 mm |
| `ANALOG` | Net-(R8-Pad1), I_SENSE_TLMRY, +3V3A, ISNS_P, ISNS_N | 0.5 mm | 0.25 mm |
| `GND` | GND | 2.0 mm / pours | 0.3 mm |
| `Default` | everything else | 0.5 mm | 0.4 mm |

`.kicad_dru`: rev D's (`HV to pour` 2.5 mm, `HV to board edge` 2.0 mm, `COIL_N to DRAIN` 2.5 mm, `COIL_P to COIL_N`
1.25 mm, `U2 pin pitch`, `R9 pin pitch`). The `.kicad_pro` is rev D's with the names changed to rev E.

### Text

- Silkscreen: "POLARIZATION SWITCH rev E G. Zongo" and the two-line 222 V warning.
- Fabrication layer, below the outline: the rev E line, the stack order, J3 and bus pins 1/3, the firmware
  sequence, and the XFER warnings.
- Title blocks (board and schematic): Rev E, 2026-10-14. The schematic's bus box is now "BUS, 12 V INPUT & BULK
  CAP", with J3 and a note; the off-sheet notes have a "REV E" section.
- Grace's bench notes on the rev C schematic ("WORKS on PCB", 2026-10-14) belong to the rev C hardware and are
  not copied here.


## Checks (all on exactly these files)

| Check | Result |
|---|---|
| ERC (`kicad-cli sch erc --severity-all`) | **0 errors, 0 warnings** |
| DRC with schematic parity (`kicad-cli pcb drc --schematic-parity --severity-all`) | **0 violations, 0 unconnected, 0 footprint errors** |
| Net classes, read back by pcbnew from the saved board | all as intended |
| Netlist against rev D, pin by pin | 34 nets in both; **only J3.1 -> +12V and J3.2 -> GND added**, nothing else moved |
| Outline and holes against Patrick's board | Edge.Cuts 99.95..180.05 x 59.95..120.05 (identical); holes at (104, 64), (176, 64), (104, 116), (176, 116), as his |
| Washer circles (no non-GND copper within 3.5 mm of a hole centre) | clear: nearest 5.06 mm (H3, C7 pad) |
| Simulation (`polarization_switch_rev_E.asc`): `ltspice_tools.verify`, then `-netlist` / `-b` | 112 symbols, 242 pins, 378 wires: **0 connection problems, 0 warnings, 0 netlist mismatches.** All **74 measurements equal rev D's** to the last digit (the circuit is the same; only text changed) |


## Bill of materials and Digi-Key list

- `polarization_switch_rev_E_BOM.xlsx`: Grace's workbook format, 30 lines, 39 parts. It is rev D's list plus J3,
  with the "Digi-Key (qty 1)" column.
- `polarization_switch_rev_E_digikey.csv`: the same list as a Digi-Key myLists upload, 30 lines, 40 parts.
  - J4's shunt has its own line, and J2 + J3 (the same Phoenix part) are one line of 2.
  - Upload it to myLists and map the columns to the fields of the same name.
  - F1's cut-tape number (F2979CT-ND) is inferred from Digi-Key's numbering (open item 2).


## Open items for this board

1. **Q2 stock.** Digi-Key lists R6020KNJTLCT-ND, but two stock snapshots disagreed (3,286 vs backorder).
   R6020JNJGTL fits the same footprint but is a different die. Re-simulate before using it.
2. **F1's cut-tape number** is inferred: F2979CT-ND (reel F2979TR-ND). If the upload rejects it, order
   0157002.DRT in cut tape (not 0157002.DR).
3. **Bench, K1 and D5:** as rev D. Check K1's operate and release times with C8 fitted (interlock 6.1 ms
   simulated). Check D5's temperature over repeated shots.
4. **Footprints to check before ordering**, as rev D: TO-263-2 against Rohm's LPTS, R_Shunt_Ohmite_LVK12,
   Fuseholder_Littelfuse_Nano2_157x.
5. **The stack interconnect** (HANDOFF item 35). J1 is a 2.54 mm 2 x 10 pattern at the same place on all three
   boards. Choose the connector with the standoff length: a socket here, a stacking socket on the front end, and a
   bottom-mounted header on the acquisition board. The tallest part on this board is C1 (10.5 mm).
6. **Before the first power-up:** check J3's polarity (pin 1 = +12 V). Continuity-check J1 pins 13-11, 13-14 and
   13-15 for bridges.
7. **Re-export gerbers, drill files and PDFs from KiCad** before ordering. There is no `export/` folder.
8. Optional: shorten the gate run (22.8 mm, 6 vias) and the two diagonals by hand.


## Files

| File | What it is |
|---|---|
| `polarization_switch_rev_E.kicad_sch` | the schematic (A3, boxed sections; rev D plus J3) |
| `polarization_switch_rev_E.kicad_pcb` | the board (80 x 60) |
| `polarization_switch_rev_E.kicad_pro` | the project: rev D's net classes |
| `polarization_switch_rev_E.kicad_dru` | custom rules (rev D's) |
| `polarization_switch_rev_E_BOM.xlsx` | the bill of materials, with Digi-Key part numbers |
| `polarization_switch_rev_E_digikey.csv` | the same list, ready to upload as a Digi-Key list |
| `polarization_switch_rev_E.asc` | the board-level LTspice simulation (rev D's circuit, rev E text) |
| `polarization_switch_rev_E_3D.png` | KiCad's 3D render of the top side |
