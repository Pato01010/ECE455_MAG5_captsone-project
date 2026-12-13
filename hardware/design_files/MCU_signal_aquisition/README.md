# Acquisition board, Rev E (2026-10-14): the 80 x 60 stack

**Author:** Grace Zongo
**Tool:** KiCad 10.0.6, LTspice 24.1
**Board:** 80 x 60 mm, 1 mm corner radius, 2 layers, 1.6 mm: **Patrick Muyenzi's power-board outline**, with his
four M3 holes (4 mm in from each edge, a 72 x 52 mm pattern). The top board of the stack: the NUCLEO-G474RE
carrier. On the sheet the outline sits where his does (100..180 x 60..120 mm), so the boards overlay in KiCad.
**Built from:** rev C (an earlier revision, not in this repository) (2026-10-01; moved into `obsolete/` by Grace on 2026-10-15). That folder and every other folder are unchanged.

> The KiCad files in this folder are the source (HANDOFF rule 14). Edit them in KiCad through the
> `.kicad_pro` (trap 90), and do not run anything in `../../tools/` against them. KiCad creates a
> `.kicad_prl` the first time the project is opened; that is normal.

**What Rev E is.** Grace, 2026-10-14: Patrick's power board (`Downloads/MEJ2D1209SC converter`: an isolated
MEJ2D1209SC with LT3045 / LT3094 regulators, +/-5 V out) replaces her power board, and her boards take its
dimensions and hole positions "for modularity". Everything is SMD, 1206 or larger, with parts on the bottom where
needed.

Patrick's board gives the stack only +/-5 V (isolated; its 0 V is AGND). Her rev C power board also gave the stack
12 V on the bus, 3V3A, 3V3D, the AGND-GND join and an enable for -5 V. So this board keeps **rev C's circuit** (the
ADC driver, the comparator, the timebase and the XFER readback, value for value) and takes on three jobs:

| Change | Rev C | Rev E | Why |
|---|---|---|---|
| Outline | 93.2 x 58 mm, holes 5 mm in | **80 x 60 mm, holes 4 mm in**, 1 mm corners | Patrick's board |
| **U4 + L1 + F1 (new): the Nucleo's 5 V** | the Nucleo took 3V3D from the power board through J3 | **12 V -> 5 V buck**, TI LMR51430XFDDCR (500 kHz, forced PWM), from bus pins 1/3, into the Nucleo's **E5V (CN7-6)**. F1, a 0.5 A PTC, on its input | Grace's choice (asked): Patrick's +5 V is his isolated analog rail; the Nucleo would put its digital current on AGND |
| **U3 (new): 3V3A** | from the power board, bus pin 20 | **LT3045 here**, 3.32 V from E5V. It still feeds the polarization board's INA180 through bus pin 20 | the power board is gone |
| **R17 (new): the AGND-GND star** | on the power board | **0 ohm here, at U2's GND pin**. AGND arrives on bus pins 6/8/10, beside BP_OUT (pin 9) | the stack's one join; BP_OUT is read against the front end's own ground |
| J3 (link) | open when the Nucleo is USB-powered | **closed**: the Nucleo's own 3V3 (from E5V) feeds the carrier's 3V3D | the Nucleo is now the 3V3D source |
| N5_SHDN (PB7 -> bus 19) | enabled the power board's -5 V | **gone**: bus pin 19 and PB7 are spare | Patrick's -5 V has no enable |
| J1 / J2 (morpho) | 2 x 19 sockets | **2 x 18** (Sullins PPPC182LFBN-RC) | a 2 x 19 reaches into the corner holes' washer circles. Rows 1-18 carry every pin used here (CN7-34, PB0, is the last); the Nucleo's row 19 overhangs, unconnected |
| J4 (bus) | top side, beside the Nucleo | **2 x 10 male header on the BOTTOM**, at x 62 mm (the bus position on all three boards), pins down into the front end's socket | at 80 mm wide the Nucleo covers the rev C spot |
| Passives | 0805 | **1206, hand-solder pads** | the rule (1206 or larger) |

Values forced by Digi-Key's quantity-1 stock: C5 2.2 nF is 5 % C0G (a 1 % part exists only in 0603); R1 665 k is
thick film (no 665 k thin film in 1206); R16 33.2 k is 1 %. Y1 (the TCXO) is still to choose (HANDOFF item 25).

**The stack, bottom to top:** Patrick's board, the polarization switch, the analog front end, this board (Nucleo on
top). 12 V reaches this board on bus pins 1/3 from the polarization board's J3; +/-5 V reaches the front end on its
J4 from Patrick's J2. **Set the Nucleo's JP5 to E5V, seat the Nucleo with row 19 (pins 37-38) outside the
sockets, and do the [rev E bodge](#rev-e-bodge-2026-11-15) first: J1 and J2 are mirrored** (HANDOFF trap 123).

Part names are KiCad references. The simulation keeps the circuit names of the rev B/C simulation (HANDOFF 5.5).


## The board

![Rev E, top](acquisition_rev_E_3D.png)

![Rev E, bottom (J4, the bus header)](acquisition_rev_E_3D_bottom.png)

**How it was made.** Placed and routed again from the rev E netlist with the project's placer and router, run as
**copies in the session scratchpad**, with rev E additions (HANDOFF traps 108-113):
- the 80 x 60 outline with 1 mm corners, and a circular copper keep-out round each hole (the 7 mm washer);
- escapes for the Nucleo sockets' outer rows: between the corner washers and the edge band, those pins can only be
  reached between two pads of the inner row (0.245 mm a side), which the router cannot search, so the escapes are
  laid as geometry, one per gap;
- routing channels kept free of parts: between the bus header and CN7, and outside both sockets;
- a ground track from U2's GND pin to R17, laid before any signal (otherwise U2's ground could end up on an island
  of pour that the signal tracks box in).

The constraints are rev C's: the ADC driver, comparator, timebase and XFER-readback groups; the buck's switch node
at least 10 mm from the ADC driver, the comparator inputs and the clock; the morpho sockets and the bus at fixed
positions, J4 on the bottom. 24 placements were made (16 with the final rules) and over 30 routes run. This is
placement 43 routed with RLY_CMD, I_SENSE and V12 first: **every connection routed**. Two finishing repairs, both
checked by the DRC below:
- J4 pin 2 (GND), boxed in by tracks on both layers, is tied to pin 4 by a 2.54 mm track on the bottom;
- the piece of top pour under C8's ground pad gets one stitching via to the bottom pour.

**What is where** (board coordinates, origin at the top-left corner, x right, y down):
- **J1 (CN10) and J2 (CN7)** at the Nucleo's morpho positions: columns at x 8.2 / 10.8 and 69.2 / 71.8, pin 1 at
  the bottom (y 51.6).
- **J4 (the bus)** on the bottom at x 60.7 / 63.3, y 18.6-41.4, pad 1 at (63.27, 18.57) as on the other boards.
  J3 (the 3V3D link) is beside it at (56.4, 28-30.5), and the XFER readback (R11, R12, D2) below J3.
- **Analog**, top centre: U1 (LT1719) at (27.9, 13.6) with R1-R5, C3, C4, TP1 and TP2; U2 (AD8605) at (42.1, 19.4)
  with D1, R6-R10, C2, C5, C7 and TP3; R17 (the star) at (45.7, 22.7) beside U2; Y1 (TCXO) at (41.6, 24.1) with
  C6; C1 and C8 (3V3A) between U2 and J4.
- **Buck**, lower left: F1 at (37.5, 38.5), C9, C12-C15, U4 at (35.1, 51.6), C10, C11, L1 at (41.0, 53.3), R13, R14.
- **3V3A**, lower right: U3 at (54.3, 48.3), with C16, C17, R15, R16 and C18 in a row along the bottom edge.

**Measured on the finished board** (track length, vias):

| Net | Rev E |
|---|---|
| Net-(J4-Pin_9) (BP_OUT, bus to the ADC driver) | 30.7 mm, 0 vias |
| Net-(J2-Pin_28) (ADC_PIN to CN7-28, PA0) | 30.1 mm, 2 |
| Net-(J1-Pin_25) (CMP_OUT to CN10-25, PB10) | 29.4 mm, 2 |
| Net-(J2-Pin_29) (Y1 to CN7-29, OSC_IN) | 50.9 mm, 3 |
| Net-(U4-SW) (the buck's switch node) | 5.0 mm, 0 |
| /E5V | 71.1 mm, 2 |
| /V12 | 33.8 mm, 1 |
| 3V3A | 135.4 mm, 13 |
| /AGND (bus pins 6/8/10 to R17) | 17.7 mm, 0 |
| /XFER, /XFER_SENSE | 25.8 mm, 1; 39.0 mm, 4 |

In all: 417 segments and 178 vias, 122 of them GND (pour stitching and one beside each surface GND pad).

### Net classes and rules (rev C's, plus the new supply nets)

| Class | Nets | Track | Clearance |
|---|---|---|---|
| `GND` | GND | 0.8 mm / pours | 0.2 mm |
| `RAIL` | 3V3A, 3V3D, Net-(J2-Pin_16), **/E5V, /V12, Net-(U4-EN), Net-(U4-SW)** | 0.6 mm | 0.2 mm |
| `HIZ` | Net-(C7-Pad2), Net-(D1-COM), Net-(C4-Pad1), Net-(U1-+IN), Net-(U1--IN) | 0.35 mm | 0.3 mm |
| `Default` | everything else | 0.35 mm | 0.2 mm |

The `.kicad_pro` is rev C's with the names changed to rev E and the four new patterns (bold). No `.kicad_dru`, as rev
C: nothing on this board exceeds 12.6 V. The HIZ patterns and Net-(J2-Pin_16) still key on auto-generated net names
(trap 93).

### Text

- Silkscreen: "ACQUISITION rev E G. Zongo" and "NUCLEO-G474RE: JP5 on E5V; close J3".
- Fabrication layer, below the outline: the rev E line, the stack and J4 on the bottom, the 2 x 18 sockets, the
  power path, and R17 / the spare pin 19.
- Title blocks (board and schematic): Rev E, 2026-10-14. The schematic (now A3) has three new boxes - "NUCLEO 5 V
  (rev E): 12 V BUCK", "3V3A REGULATOR (rev E)" and "AGND STAR (rev E)" - and a "REV E" notes box.


## Power on this board

| Block | Parts | Numbers |
|---|---|---|
| Input | F1 SMDH1206B050TF (0.5 A hold), C10 100 nF at U4's VIN, C9 10 uF | 12 V bus, 11.4-14.4 V |
| Buck | U4 LMR51430XFDDCR, C11 100 nF bootstrap, L1 10 uH Wurth 74438357100 (Isat 4.6 A) | 500 kHz forced PWM: no light-load bursts in the 0.8-3 kHz band. Ripple current 0.58 A p-p at 12 V, 0.65 A at 14.4 V |
| Output E5V | C12-C15, 4 x 10 uF 25 V X7R (about 32 uF at 5 V); R13 100 k / R14 13.7 k | 0.6 V x (1 + 100 / 13.7) = **4.98 V** (TI's 5 V design). Load: the Nucleo (about 0.1 A) and U3 |
| 3V3A | U3 LT3045EMSE: R16 33.2 k SET (3.32 V), C18 4.7 uF SET capacitor, R15 1.5 k ILIM (100 mA), C17 / C16 10 uF in / out, PGFB to OUT, PG unused | Load under 10 mA (U1, U2, the clamps, MID, the polarization board's INA180) |
| Star | R17 0 ohm, AGND to GND, tracked to U2's GND pad | No supply current crosses it; open it to break the join for a test |

U3 runs from E5V, so its current returns on GND, not AGND. +5VA (bus 5) is not used here.


## Pin assignments

Rev C's table (rev C's README, not in this repository, "Pin assignments") stands, with these changes:

| Signal | Morpho | STM32 | Bus (J4) | Rev E |
|---|---|---|---|---|
| N5_SHDN | CN7-21 | PB7 | 19 | **removed**: both spare |
| E5V | CN7-6 | - | - | **new**: the buck's output; the Nucleo's JP5 on E5V |
| Nucleo 3V3 | CN7-16 | - | 14 (3V3D) | through J3, now **closed**: the Nucleo is the source |
| V12 | - | - | 1, 3 | **new here**: 12 V in, to F1 / U4 |
| AGND | - | - | 6, 8, 10 | **new here**: to R17 |

Signal levels, Path A and the XFER readback are rev C's: the circuit between J4 and the morpho sockets did not change
(see the rev C README). **The firmware timing table is rev C's without its boot step "N5_SHDN HIGH".**


## Checks (all on exactly these files)

| Check | Result |
|---|---|
| ERC (`kicad-cli sch erc --severity-all`), in this folder | **0 errors, 0 warnings** |
| DRC with schematic parity (`kicad-cli pcb drc --schematic-parity --severity-all`) | **0 violations, 0 unconnected, 0 footprint errors** |
| Net classes, read back by pcbnew from the saved board | all as intended |
| Netlist against rev C, pin by pin | J1/J2 pins 37/38 gone (2 x 18); J4.1/3 -> V12, J4.6/8/10 -> AGND; J4.19 and J2.21 (N5_SHDN) disconnected; J2.6 -> E5V; U3, U4, L1, F1, C9-C18 and R13-R17 on their own nets. **Nothing else moved** |
| Outline and holes against Patrick's board | Edge.Cuts 99.95..180.05 x 59.95..120.05 (identical); holes at (104, 64), (176, 64), (104, 116), (176, 116), as his |
| Bus pads against the polarization board's J1 | 20 pads coincide within 5 um |
| Washer circles (no non-GND copper within 3.5 mm of a hole centre) | clear: nearest 4.92 mm (socket pads at the corners) |
| Simulation (`acquisition_rev_E.asc`): `ltspice_tools.verify`, then `-netlist` / `-b` | 66 symbols, 145 pins, 212 wires: **0 connection problems, 0 warnings, 0 netlist mismatches**. 80 measurements x 8 steps against a fresh run of rev C's file: 55 identical, 25 within LTspice's run-to-run scatter (largest 0.1 mV on a near-zero minimum and 2.3 % on a 3.6 uA capacitive current). The design checks (ADC headroom, CMR margin, hysteresis, readback levels) agree within 0.1 %. The circuit is rev C's; only text changed |


## Bill of materials and Digi-Key list

- `acquisition_rev_E_BOM.xlsx`: Grace's workbook format with the "Digi-Key (qty 1)" column, 32 lines, 48 parts.
  The NUCLEO-G474RE is bought separately and is not listed.
- `acquisition_rev_E_digikey.csv`: the same list as a Digi-Key myLists upload, 29 lines, 48 parts. Y1 (to choose)
  is left out; J3's shunt has its own line. Upload it to myLists and map the columns to the fields of the same name.
- Yageo RC1206FR numbers marked "by YAGEO's numbering" (R6, R14, R15, R16) follow the series' Digi-Key pattern
  (311-<value>FRCT-ND), whose listings exist; check them in the upload.


## Rev E bodge (2026-11-15)

J1 and J2 use KiCad's `PinSocket_2x18` pad pattern, which is mirrored for a Nucleo plugged in face up (HANDOFF trap
123): in every row the two columns are swapped, so Nucleo pin 2k-1 sits on pad 2k and pin 2k on pad 2k-1. Rev F
fixes the board (a later revision, not built and not in this repository). To use a rev E board until then, do
both tables below and flash the firmware's `reve` build (`build.ps1 reve`, then `flash.ps1 reve`).

The same two tables are on the schematic (red headings, lower left of the sheet) and on the board's Cmts.User
layer, below the outline. [`nucleo_seating/`](nucleo_seating/README.md) lists every used pad and how the fault was
found.

**Cut and wire.** Cut the track where the table says, then wire from the point named to the "Move to" pad.
Coordinates are the board file's (mm, as KiCad shows them). The Y1 row is a cut only: pad 29 already carries the
clock track from Y1, the TCXO footprint, which is not fitted. The track runs 51 mm past the ADC driver to Y1's
empty output pad; cut it so I_SENSE does not carry that stub, and so a TCXO fitted later cannot drive I_SENSE. Its
cut has 1.35 mm to the nearest other copper (REC's via); on the bottom, the track passes 0.4 mm from I_SENSE's via.
**Kapton tape** is thin polyimide tape (amber, about 0.05 mm, heat-proof, insulating): wrapped once round the
Nucleo's CN10-31 bottom pin, the socket's contact touches tape instead of the pin.

| Net | Now on | Move to | Where it leaves the socket | Cut | Wire from |
|---|---|---|---|---|---|
| E5V | J2-6 | J2-5 | top, via at (166.7, 106.0) | between the socket and the via | the via |
| REC | J2-28 | J2-27 | top, diagonal to a via at (163.5, 72.5) | top, just outside the socket | that via |
| Y1 clock | J2-29 | none | bottom, to a via at (165.7, 72.7) | top, just past that via | none |
| I_SENSE | J2-30 | J2-29 | top, via at (166.7, 74.9) | between the socket and the via | the via |
| XFER_SENSE | J2-34 | J2-33 | via right at the socket edge (167.5, 69.7), bottom to a via at (161.9, 75.3) | bottom, between the two vias | via (161.9, 75.3) |
| CMP_OUT | J1-25 | J1-26 | top, out the right edge, no via for 15 mm | top, just right of the socket | the via at (126.0, 71.6) |

**No cut.**

| What | What to do |
|---|---|
| J2 pads 1-4 (TUNE, BLANK2, GATE, RLY) | Nothing on the board: flash the firmware's reve build |
| 3V3D (J2 pad 16) | Take off J3's shunt. Wire J3 pin 1 to the Nucleo's 3V3 (CN6) |
| GPS pulse (PB3 lands on J1 pad 32, GND) | One layer of Kapton tape on the Nucleo's CN10-31 bottom pin |
| Ground pads (BOOT0, PB7, PC7, an NC pin) | Leave them: the firmware reads PB7 and PC7 |

**How the firmware knows.** PB7 (CN7-21) and PC7 (CN10-19) have their pull-ups on. In rev E's sockets both land on
ground pads (J2-22, J1-20) and read low; on rev F, on wires or bare, both read high. The banner and `status` show
the build's pin map and what the seating check reads, and real shots are refused when the two disagree (dry runs
still work). See `firmware/README.md`, "Pins".

**Before the first power-up after the bodge (power off, meter on beep):**
- Each cut: the "Wire from" point beeps to its "Move to" pad and is silent to its "Now on" pad.
- The Y1 cut: J2 pad 29 is silent to Y1's pad 3 (its output pad, at (143.0, 83.0)).
- The Kapton: with the Nucleo seated and the GPS unplugged, D3 on the Nucleo's CN9 (PB3, the same pin as CN10-31)
  is silent to GND.
- With the Nucleo seated: J2 pad 33 beeps to the Nucleo's A3 (PB0).
- J3 pin 1 (3V3D) beeps to the Nucleo's 3V3; J3 pin 2 (pad 16) is silent to it.

## Open items for this board

1. **Y1, the TCXO, is still to choose** (HANDOFF item 25). The footprint is the 3.2 x 2.5 mm placeholder.
2. **Before the first power-up:** set the Nucleo's **JP5 to E5V**, and continuity-check J4 pins 13-11, 13-12,
   13-14 and 13-15 (XFER beside I_SENSE, GND, 3V3D and TUNE), as rev C. J3's shunt stays **off** on rev E: the
   bodge wires J3 pin 1 to the Nucleo's 3V3 instead (the silkscreen's "close J3" is for straight sockets).
3. **Firmware:** no N5_SHDN step at boot; PB7 and bus pin 19 are spare.
4. **The bus header J4** mounts on the bottom: choose its pin length with the standoffs and the front end's
   stacking socket (HANDOFF item 35). Fit the four corner screws before plugging the Nucleo in (row 19 overhangs).
5. **Bench the buck:** ripple at E5V, and look for 500 kHz on BP_OUT and ADC_PIN. The buck sits 10 mm or more from
   the ADC driver, the comparator inputs and the clock, and its switch node is 5 mm long.
6. **Optional, by hand:** Y1's clock runs 51 mm (3 vias) to CN7-29; moving Y1 nearer CN7 would shorten it.
7. **Re-export gerbers, drill files and PDFs from KiCad** before ordering. There is no `export/` folder.
8. **J1 and J2 are mirrored: do the [rev E bodge](#rev-e-bodge-2026-11-15) before the 12 V goes on with the
   Nucleo seated.** Fixed in rev F. (A first diagnosis on 2026-11-14, "seated one row off", was wrong.)
9. Rev C's open items that concern the circuit still apply (rev C's README, not in this repository): every signal figure
   is COMPUTED, PROVISIONAL (rule 7); the ADC headroom decision; the STM32 levels to check against DS12288, which is
   now in `firmware/docs/`.


## Files

| File | What it is |
|---|---|
| `acquisition_rev_E.kicad_sch` | the schematic (A3: rev C's sections plus the 12 V buck, 3V3A and AGND star boxes, a REV E notes box, and the two bodge tables) |
| `acquisition_rev_E.kicad_pcb` | the board (80 x 60); the bodge tables on Cmts.User |
| `nucleo_seating/` | the mirrored sockets: what happened on 2026-11-14, every used pad, the checks after |
| `acquisition_rev_E.kicad_pro` | the project: rev C's net classes, with the new supply nets in RAIL |
| `sym-lib-table` | points at `../../tools/lib/magnetometer.kicad_sym` (the LT1719 among others) |
| `acquisition_rev_E_BOM.xlsx` | the bill of materials, with Digi-Key part numbers |
| `acquisition_rev_E_digikey.csv` | the same list, ready to upload as a Digi-Key list |
| `acquisition_rev_E.asc` | the board-level LTspice simulation (rev C's circuit, rev E text) |
| `acquisition_rev_E_3D.png`, `acquisition_rev_E_3D_bottom.png` | KiCad's 3D renders of the top and bottom |
