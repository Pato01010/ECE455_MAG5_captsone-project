# Water vessels: printed coil formers and end plates

Printed replacements for the two 2.75 in acrylic tubes of the rev C sensor head (HANDOFF item 68). The proton-rich
liquid goes in a bottle, one bottle per former. Each former carries one half of the counter-wound coil. Two end plates
hold the formers 80 mm apart and keep the bottles in.

| Assembled | Cut open (bottles blue, windings copper) |
|---|---|
| ![assembly](images/assembly.png) | ![cutaway](images/assembly_cutaway.png) |

The windings and bottles in the pictures are drawn at their nominal size. They are not part of the print.

## 1. Print on the P2S

Each plate is sliced once per filament type. The colour is not set: pick the AMS slot on the printer.

| File | What | PLA | ASA | PETG |
|---|---|---|---|---|
| `print/formers_x2_<type>.gcode.3mf` | both formers, standing on end | 5 h 10 min, 225 g | 5 h 10 min, 183 g | - |
| `print/end_plates_x2_<type>.gcode.3mf` | both end plates, bosses up | 3 h 14 min, 130 g | 3 h 17 min, 106 g | - |
| `print/formers_x2.gcode.3mf`, `print/end_plates_x2.gcode.3mf` | the same, Bambu PETG HF | | | 3 h 52 min / 2 h 33 min |
| `print/winding_jig_caps_x2_PLA.gcode.3mf` | both winding-jig caps (section 3), outer face down. A draft: 0.28 mm layers, 2 walls, 10 % infill | 27 min, 13 g | - | - |
| `print/tie_rods_x2_nuts_x4_<type>.gcode.3mf` | 2 tie rods lying on their flat, 4 thumb nuts flange down (section 2). 0.08 mm High Quality, solid, 4 walls | 2 h 25 min, 17 g | 2 h 26 min, 14 g | - |

All of them are sliced for:
- printer: Bambu Lab P2S, 0.4 mm standard nozzle
- plate: Textured PEI. PLA uses a 55 °C bed, ASA 90 °C, PETG 70 °C.
- PLA and ASA: the Generic profiles, so any brand of that type can be mapped
- layers: 0.20 mm (the jig caps 0.28 mm, the tie rods and nuts 0.08 mm)
- supports: none
- ASA: an outer 5 mm brim on both plates, against warping

**To print:** copy a file to the printer's USB drive, or open it in Bambu Studio and choose **Print plate**. Map
filament 1 to a slot of the same type: on the bench P2S, A1-A3 hold PLA and A4 holds ASA. The `Grace_formers_...`
copies on that drive are these files. Its `Grace_end_plates_...` copies are older: they hold the formers 76 mm
apart. The end plates were re-sliced on 2026-11-15 for the 650-turn coil, with the bosses 80 mm apart. The new
copies are named `Grace_end_plates_80mm_x2_<type>_<time>`.

**Filament:**
- **The formers.** PLA softens at 55-60 °C, ASA near 100 °C. The 650-turn coil dissipates about 5.8 W while
  polarizing. That heats the winding roughly 17 °C over the room (scaled from HANDOFF item 68's estimate of 40 °C at
  13.9 W). So PLA formers are fine indoors; keep the head out of hot sun. ASA is the safer choice for the field.
- The end plates stay cooler, so either PLA or ASA works for them.
- Avoid metal-filled, magnetic or carbon-fibre filament anywhere in the head.

**For a different PETG, another nozzle or another printer**, open `stl/former.stl` and `stl/end_plate.stl` in Bambu Studio
and slice with these settings:

| Setting | Formers | End plates |
|---|---|---|
| Process | 0.20 mm Standard | 0.20 mm Standard |
| Wall loops | 4 (the 3 mm wall and the flanges come out solid) | 3 |
| Wall generator | Arachne | Arachne |
| Sparse infill | 25 % | 25 % |
| Brim | outer only, 5 mm | auto |
| Supports | off | off |
| Orientation | as in the STL: standing on the end near the flat-topped flange | as in the STL: bosses up |

Every overhang is 45° or less, so neither part needs supports. Remove the brim from the formers after printing.

## 2. Parts to buy

| Qty | Part | Notes |
|---|---|---|
| 2 | Bottle: Thermo Scientific Nalgene 2189-0008, 250 mL wide-mouth HDPE, 61-62 mm OD x 131-132 mm tall | U.S. Plastic item 69030, about $2.78 each, sold singly. Their listing contradicts itself on whether the cap is included, so check. Any bottle up to 63 mm OD and 132 mm tall fits |
| 2 | Nylon 6/6 threaded rod, M6 x 1.0 or 1/4-20, 180 mm | one 300 mm rod is not enough for both |
| 2 | Nylon hex nut, same thread | base end |
| 2 | Nylon wing nut, same thread | bottle end, so no tools are needed |
| 4 | Nylon washer, same size | 1/4 in SAE washers (18.6 mm) still clear the plate's flat edge |

Nothing ferrous goes in the head: no steel rod, nut or washer.

**Or print the rods, nuts and washers** (2026-11-17): `print/tie_rods_x2_nuts_x4_<type>.gcode.3mf`, from
`tie_rods.py`.
- **Rod:** 180 mm, with an M6 x 1.0 thread on the last 18 mm of each end: 13 mm outside the plate and 5 mm inside
  its hole. The middle is plain, 5.9 mm, in the plates' 6.8 mm holes. It prints lying down on a 0.45 mm flat, so
  its walls run along the rod and carry the clamping load. The flat trims only the thread crests on that side.
- **Thumb nut:** 9 mm tall, with an 18 mm flange that acts as the washer and a 13 mm knurled grip. It prints flange
  down. Its thread is the rod's profile grown by 0.2 mm, for printed parts: 0.34 mm of the 0.54 mm thread depth
  engages.
- Hand-tight only. A nylon M6 nut also fits the printed rod.
- A non-magnetic metal rod (brass, aluminium) would also work. Check it with a magnet first: stainless threaded rod
  is often magnetic after rolling. Nylon or the printed rods avoid the question.

## 3. Assemble

1. **Test-fit.** Slide a bottle into each former, and each end-plate boss into each end of each former. A boss
   should go in with a light push.
2. **Wind each former on its own, before assembly.** Shared end plates could not be wound: while one half turned, the
   other tube would swing through the wire. The coil is 23 AWG heavy build (2026-11-15). Per half: 5 full layers from
   flange to flange, about 130 turns each (the upper layers may take a turn or two more on flange B's slope), about
   650 in all. `coil_winding.html` shows every step in 3D, with the expected values for your own turn count.
   - Start at **flange A**, the flange with the flat winding face, near the end that was on the bed. Bring the start
     lead out through one of its two slots.
   - Finish at **flange B**, the one with the 45° face, out through the slot on the same side. Layers 1, 3 and 5 run
     A to B; layers 2 and 4 run B to A.
   - Keep the winding below the flange rims. Lay a straight edge across the round part of both rims, away from the
     flats: no wire may stand above it. At 0.632 mm wire, the fifth layer sits 0.4 mm below the rims. Do not start a
     sixth layer.
   - The fifth layer stands 0.3 mm proud of the flats. That is why the end plates hold the formers 80 mm apart: the
     windings stay 3.8 mm apart. End plates printed before 2026-11-15 hold them 76 mm apart, where the windings
     would press together. Reprint those.
   - Wind both formers the same way: same start flange, same direction around. Label the leads S1 and F1 (start and
     finish) on former 1, S2 and F2 on former 2.
   - The halves become counter-wound when F1 is joined to F2. S1 and S2 are then the ends of the coil, to the cable
     and the 1.5KE300CA.
   - Check each half: about 9.96 ohm at 20 °C, the two within 1 %. Then S1 to S2: about 19.9 ohm and 39.8 mH at
     1 kHz. About 34.9 mH means the halves aid instead: join F1 to S2, and use S1 and F2 as the ends. Measured on
     2026-11-17: 10.1 ohm and 18.00 / 18.06 mH per half, so expect about 20.2 ohm and 38.4 mH for the pair, or about
     33.7 mH if the halves aid (section 4).
   - On a coil winder, see "Winding on the coil winder" below.
   - The wire on hand is BAE Wire 23 AWG HPN, red, MW80/155C: heavy-build polyurethane-nylon. Its coating solders
     through at about 400 °C, so the leads can be tinned without scraping.
3. **Fill each bottle to the brim and cap it.** In use the axes are horizontal, so any air lies along the top of the
   bottle, inside the coil.
4. **Base plate.** Lay one end plate down with the bosses up, and put the rods through its two small holes, with a
   washer and hex nut underneath (printed parts: a thumb nut, flange against the plate).
5. **Formers.** Stand both formers on the plate, flange A down and the flats facing each other. Each boss goes into a
   bore.
6. **Bottles.** Slide each bottle in base first, so that the bottom of the bottle sits on the boss at the flange A end.
   The winding then covers the straight part of the bottle, from 9 mm to 90 mm above its base. Inserted cap first, the
   shoulder and neck would sit inside the winding instead.
7. **Top plate.** Put the second end plate on top, bosses down into the bores, then washers and wing nuts (or thumb
   nuts). Hand-tight is enough.
8. **To change a bottle:** take off the wing nuts and the top plate, then pull the bottle out, or push it through
   the 20 mm hole in the base plate.

### Winding on the coil winder

The coil was wound on a Yulveda 900 RPM automatic winder (18-46 AWG, 10 mm smooth spindle rod, two clamping cones).

- **Jig caps.** Print two (`print/winding_jig_caps_x2_PLA.gcode.3mf`, or `stl/winding_jig_cap.stl`). Push one into
  each end of the bore. Each cap plugs 5 mm into the bore, and its shoulder sits on the tube end, inside the tube OD,
  so the leads pass over it through a notch. The rod goes through the 12 mm hole. The winder's cones press into the
  45° seats on the caps' outer faces, which centres the former and drives it by friction.
- **Before powering on:** with a bare former on the rod, turn it by hand and run the carriage end to end. The flanges
  reach 38.5 mm from the axis and must clear the carriage and the lead screw.
- **Settings used:**

  | Screen | Value | Why |
  |---|---|---|
  | Wall thickness | 0.63 | the wire diameter (the menu's translation) |
  | Axis width | 80.9 | 81.5 between the flanges minus one wire diameter (the manual's rule for wire over 0.5 mm) |
  | Single layer laps | 126 to start | the step per turn is axis width / laps: 80.9 / 0.632 = 128 at most. Gaps on layer 1: raise it by 1-2; wire climbing: lower it |
  | Target laps | 5 x single layer laps (630 at 126) | stops at the end of layer 5. More would start a sixth layer above the rims |
  | Starting point | the nozzle at the start flange's inner face | the carriage homes to the left, so the start flange goes on the left |
  | Rotation speed | 2, then 3-4 after layer 2 | |
  | Rotation direction | forward, the same for both formers | |
  | Single layer stop | Yes | pauses after each layer to check it and tape the end turns |
  | Spindle lock | Yes | holds the former while paused |
  | Number of groups | 1 | |

  Starting at flange B instead of A works the same, as long as both formers are wound the same way.

## 4. Dimensions

All lengths are in mm. They are set at the top of `water_vessels.py`.

| Part | Dimensions |
|---|---|
| Former tube | 69.85 OD (2.75 in, the former the coil was computed on), 3.0 wall, 63.85 bore, 142 long |
| Winding space | 81.5 between the flanges at the tube surface: about 130 turns of 23 AWG per layer (it was sized for 115 turns of 22 AWG, which need 79). 5 layers of 23 AWG heavy build reach radius 38.085: 0.415 under the flange rims. Flange A's face is flat (z 13). Flange B's face is a 45° cone from z 94.5, so the space grows 0.7 mm per layer instead of shrinking |
| Flanges | radius 38.5, cut flat at +/-37.75 on both sides; two 1.6 mm lead slots through each flange, on the sides away from the flats |
| Pair | 80.0 between axes (76.0 until 2026-11-15). The flats are 4.5 apart and the windings 3.8 apart: the fifth layer stands 0.335 proud of the flats |
| End plate | 152 disc cut flat at +/-60 so that two fit on the bed, 6 thick. Two bosses 63.2 OD x 4 at 80.0 apart, 0.33 radial clearance in the bore; they set the spacing, keep the axes parallel and close the bores. A 20 mm hole through each boss; 6.8 mm rod holes at (0, +/-48) |
| Bottle fit | 0.9 radial clearance in the bore. 134 between the bosses for a 131-132 bottle |
| Assembly | 155.5 x 120 x 154 over the flats; 156.2 wide over the windings |

**Coil, measured (2026-11-17).** Each half, wound on the winder above:
- 10.1 ohm each, and 18.00 and 18.06 mH: 0.33 % apart, well matched for cancelling uniform interference.
- At 100 kHz the meter reads 866 and 852 pF, because 100 kHz is above the coil's self-resonance. Adding back
  1/(ω²L) gives about 1.0 nF of self-capacitance per half and a self-resonance near 37 kHz (about 36 kHz for the
  pair), far above the 2.1-2.3 kHz signal. Read inductance at 1 kHz or lower: at 10 kHz this capacitance makes it
  read about 8 % high.
- Within a few percent of the figures below at either 630 or 650 turns, so they do not settle the turn count.
- Expected for the pair: about 20.2 ohm and 38.4 mH (about 33.7 mH if the halves aid), about 0.53 A and 5.7 W at
  12 V. Not measured yet.

**Coil and signal.** Computed. The "Expected values" tab of `coil_winding.html` recomputes them for any turn count,
winding temperature and cable length.
- 23 AWG, 5 x about 130 turns per half: 9.96 ohm and about 18.7 mH per half (Q about 12 at 1 kHz); the pair
  19.9 ohm and 39.8 mH.
- At 12 V (10.74 V at the coil): about 0.54 A, B_p about 3.9 mT in the liquid, 5.8 W. L/R is 2.0 ms.
- Wire: about 299 m with 300 mm leads, 0.69 kg of copper.
- The firmware expects 1.06-1.30 V on I_SENSE (1 V per A), so at 0.54 A every shot logs "I_SENSE low". It never
  aborts on that; it aborts above 1.6 A. Setting `ISENSE_LOW_MV` in `firmware/app/config.h` to about 400 would
  quiet it. Not changed.
- Against the 22 AWG design (345 turns per half at 1.30 A): about +3.1 dB of FID amplitude.
- Against 3 layers of 23 AWG (about 378 turns per half, the first plan): +4.6 dB of signal, and about +2.4 dB of
  signal-to-noise once the larger coil's own noise is counted (AD8429, at about 2.3 kHz).
- The liquid inside the winding drops from about 250 mL (water filling the acrylic tube) to about 220 mL (bottle wall
  1-1.2 mm assumed). That is about -1 dB, so about +2.0 dB in all against the 22 AWG design.

**Housing.** The head is 156.2 mm wide over the windings (155.5 over the flange flats; the plates are 152). The 6 in
Schedule 40 PVC pipe in the enclosure concept (item 73) is about 154 mm inside at nominal wall, so the head no longer
fits it. Choose a larger housing.

## 5. Checks done, and what is not checked

Done:
- `stl/checks.json`: both parts are closed meshes (0 open edges). The former's volume (95.4 cm³) matches its revolved
  profile less the flats and slots.
- No overlaps in the assembled head: both formers, both plates, both bottles (resting on the bore), both rods and both
  windings at their nominal size. The gaps are listed in `checks.json`.
- The sliced files (the end plates re-sliced on 2026-11-15; their bosses checked 80 mm apart in the G-code):
  - no supports and no slicer warnings;
  - every extrusion is inside the bed: the end plates are 7 mm from the front and back edges;
  - G-code checksum correct, P2S model id N7;
  - PETG at 245 °C (230 °C on the first layer), bed 70 °C;
  - the only unsupported paths are internal: the first solid layer over the infill under each flange top and each
    boss top.

Not checked:
- Printed in PLA (2026-11-15). The fit with a real bottle is not reported yet: the bottle figures are catalogue
  values (61-62 mm by 131-132 mm).
- The coil pair is not measured yet (each half is, section 4), and the final turn count is not reported.
- Winding against the 45° face of flange B: the end turns of layers 2 to 5 sit on a slope, so keep the wire tension
  steady there.
- The P2S's nozzle: the files assume the standard 0.4 mm nozzle. If a high-flow nozzle is fitted, re-slice.

## 6. Files

| File | What |
|---|---|
| `water_vessels.py` | the model. Every dimension is a parameter at the top. Rebuild the STLs and pictures: `blender -b --factory-startup --python water_vessels.py` |
| `slice.py` | re-slices the plates for the P2S: `python slice.py "<Bambu Studio folder>" PLA ASA end_plates_x2` (the folder holding `bambu-studio.exe`; with no type named it slices PLA, ASA and PETG, and with no plate named every plate: `formers_x2`, `end_plates_x2`, `winding_jig_caps_x2` and `tie_rods_x2_nuts_x4`). Bambu Studio's command line does not follow a profile's parent profiles, so the script merges each profile with its parents itself. Slice the jig caps in PLA only: `python slice.py "<Bambu Studio folder>" PLA winding_jig_caps_x2` |
| `winding_jig.py` | the winding-jig cap. Rebuild its STL: `blender -b --factory-startup --python winding_jig.py` |
| `tie_rods.py` | the printed tie rod and thumb nut. Rebuild their STLs: `blender -b --factory-startup --python tie_rods.py` |
| `stl/` | `former.stl`, `end_plate.stl`, `winding_jig_cap.stl`, `tie_rod.stl`, `thumb_nut.stl` (mm), `checks.json` |
| `print/` | the sliced plates |
| `images/` | the two pictures above |
| `coil_winding.html` | the winding guide: the 10 steps in 3D, and the expected values with sliders for your turn count, the winding temperature and the cable length. Open it in a browser; it loads three.js from jsDelivr |
