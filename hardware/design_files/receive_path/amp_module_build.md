# Receive path without the front-end board (2026-11-06)

The rev E analog front-end PCB is not used. The receive path is now built from two pieces:

1. **A perfboard relay board:** the rev E K_XFER relay section (K1, its driver, the head TVS and the input clamps), the
   same circuit and values, with through-hole parts where the rev E board had SOT-23 or SOD-123 parts. It keeps the
   amplifier off the head during polarization and the ~225 V switch-off spike, and it keeps the firmware's XFER checks
   (a), a2, (b), (c), (d) working **with no firmware change**. Two ways to build it (2026-11-10), same circuit:
   on perfboard, **`relay_board_perfboard/README.md`** (since 2026-11-14 laid out for an ElectroCookie half-size
   solderable breadboard: layout, drawings, build steps, checks); or as a 74 x 50 mm
   two-layer PCB, **`relay_board/README.md`** (KiCad project, gerbers ready to upload; needs two terminal blocks
   and two 1x3 headers that are not in the order file).
2. **A prebuilt in-amp:** ADI's EVAL-INAMP-82RZ with an **AD8429BRZ** at G ~9,700, then a two-part RC
   anti-alias filter into bus pin 9.

No tuning, no band-pass, no BLANK2. Shots are run **untuned** (`shot 3`, `run 100 3`; never `tuned`).
The polarization, acquisition and Patrick's boards are used as assembled: nothing is changed on them.

```
head ──► K1 COM ─┬─ NC ──► polarization J2 (polarizing current, as before)
 (D7 TVS across) └─ NO ──► 47 Ω + clamps ──► EVAL-INAMP-82RZ (AD8429, RG 0.62 Ω) ──► 330 Ω ─┬─► bus pin 9
                                                    ▲ ±5 V from Patrick's J2                 150 nF to AGND
K1 coil ◄── driver ◄── bus 13 XFER, 18 RLY_CMD, 12 GND
```

## Order list (Digi-Key)

Upload file: **`amp_module_digikey.csv`** (this folder; 19 lines, 39 parts, every line orderable in qty 1; about
$110, most of it the eval board and the two AD8429s). Stock checked on digikey.com on 2026-11-06 except the three
lines taken from the rev E BOM (R26, R2/R5, R4/R13).

| Qty | Part | Digi-Key | Stock 2026-11-06 | Why |
|---|---|---|---|---|
| 1 | EVAL-INAMP-82RZ | 505-EVAL-INAMP-82RZ-ND | 35, $55 | Bare in-amp board: DUT pads, RG pads (R1), 10 uF + 0.1 uF per rail, REF jumpered to GND, no input bias resistors or protection. **Buy the in-amp separately**: UG-261 says it ships with "an assortment of surface-mount packages" (the AD822x family it was made for); don't count on an AD8429 in the box |
| 2 | AD8429BRZ (SOIC-8) | 505-AD8429BRZ-ND | 4,240, $19.16 | 1 nV/rtHz, G = 1 + 6 kΩ/RG (1 to 10,000), ±4 to ±18 V. ADI lists it as 82RZ-compatible. One spare |
| 1 | CSR1206FTR620, 0.62 Ω 1 % 1206 | 738-CSR1206FTR620CT-ND | 104 | RG -> G = 9,678 |
| 1 | IM06GR (TE, DPDT, 12 V, 1.03 kΩ coil, 2 A) | PB1062CT-ND | 45,395, $4.20 | The rev E K1 exactly: same coil, so the firmware's XFER steps are unchanged. **Not the TQ2-12V**: its 1 A contacts are below the 1.3 A polarizing current |
| 2 | 2N3904BU | 2N3904FS-ND | 295k | Q1, Q2 (rev E MMBT3904, same die) |
| 12 | 1N4148 | 1N4148FS-ND | 548k | D1, D6, D8, D9, and D12-D19 in place of the 4 BAV99 (two in series each) |
| 4 | 1N4007G | 1N4007GOS-ND | 164k | D2-D5 (rev E S1M) |
| 1 | 1N5235BTR, 6.8 V zener | 1N5235BFSCT-ND | 82k | D10 (rev E BZX84-C6V8) |
| 1 | 1N5245BTR, 15 V zener | 1N5245BFSCT-ND | 79k | D11 (rev E BZX84C15) |
| 1 | 1.5KE300CA, 300 V bidirectional TVS | 1.5KE300CALFCT-ND | 29k | D7 (rev E 1.5SMC300CA) |
| 1 | CRGP2512F10K, 10 kΩ 2 W 500 V 2512 | A130733CT-ND | rev E BOM | R26 (the rev E part; solders across perfboard pads) |
| 2 | ERJ-P08F47R0V, 47 Ω anti-surge 1206 | 10-ERJ-P08F47R0VCT-ND | rev E BOM | R2, R5 |
| 2 | ERA-8AEB103V, 10.0 kΩ 0.1 % 1206 | P10KBCCT-ND | rev E BOM | R4, R13, input bias (matched) |
| 1 / 2 / 2 | RNMF14FTC 6.8 k / 100 k / 10 k, 1 % 1/4 W | S6.8KCACT-ND / S100KCACT-ND / S10KCACT-ND | 9.5k / 23k / 13k | R27; R28, R31; R29, R30 |
| 1 | C330C105K5R5TA, 1 uF 50 V X7R radial | 399-4389-ND | 47k | C34, the pickup delay |
| 1 | RNMF14FTC330R, 330 Ω 1 % | S330CACT-ND | 18k | Anti-alias R at the amp output |
| 1 | B32520C1154J000, 150 nF 5 % 100 V film | 495-1150-ND | 11k | Anti-alias C (3.4 kHz). The Panasonic ECQ-E1154KF is obsolete |

Not in the file: perfboard, 22 AWG wire for the head and coil paths, thin twisted pairs, and (only if the stack gap
is too small) a 2 x 10 stacking header and longer M3 standoffs. Still have rev E parts? Delete the lines for K1,
R26, R2/R5 and R4/R13 before uploading.

**Y1, the TCXO (acquisition board), is not fitted** (2026-11-10). Leave its pads empty. The Nucleo's own 24 MHz
crystal X3 is the clock: about +/-1 nT absolute, and the GPS corrects it when connected (HANDOFF items 25 and 72).
Leave the Nucleo's solder bridges as delivered (SB25 and SB26 on, SB28 off) and flash the normal build
(`build.ps1`). The banner must read `clock=HSE_crystal`; `HSI_1pct` means X3 did not start (never run shots on the
internal oscillator: about 1 % = 500 nT). To add a TCXO later: HANDOFF items 25 and 27, and `build.ps1 tcxo`.

## Relay board: the circuit, node by node

Same as `analog_frontend_rev_E` (its netlist, K1 pins in brackets). **Observe K1's coil polarity**: + to XFER.

| Node | Connects |
|---|---|
| **XFER** (bus 13) | K1 coil + [1]; R27 6.8 k; R29 10 k to GND; D9 cathode; D11 anode |
| T (delay node) | R27 other end; C34 1 uF to GND; D9 anode; D10 cathode |
| Q1 base | D10 anode; R28 100 k to GND; Q2 collector |
| K1 coil - [8] | Q1 collector; D8 anode. D8 cathode to D11 cathode (zener flyback, fast release) |
| **RLY_CMD** (bus 18) | R30 10 k to Q2 base; R31 100 k Q2 base to GND |
| **GND** (bus 12) | Q1 and Q2 emitters, C34, R28, R29, R31, R26 |
| HEAD_P / HEAD_N | the head cable; K1 COM A [3] / COM B [6]; D7 across them |
| POL_P / POL_N | K1 NC A [2] / NC B [7] -> polarization J2 (where the head used to go). R26 10 k 2 W from POL_P to GND |
| SENSE_P / SENSE_N | K1 NO A [4] / NO B [5]; R2 / R5 47 Ω to INP / INN; on each: two 1N4148 in series to AGND (anode on SENSE) and two in series from AGND (anode on AGND): D12-D15 on SENSE_P, D16-D19 on SENSE_N |
| INP / INN | to the 82RZ +IN / -IN (short twisted pair); R13 / R4 10.0 k to AGND; D1 and D6 (1N4148) anti-parallel between INP and INN; on each: a 1N4007 to AGND and a 1N4007 from AGND (both directions) |
| **AGND** | the clamps and R4 / R13; the head cable shield; wired to the 82RZ GND. Never to GND on this board: AGND meets GND only at R17 on the acquisition board |

HEAD, POL, COM and NC carry the polarizing current (1.3 A) and the switch-off spike (simulated: 236 V at the head,
220 V across K1's open contact). Use 22 AWG there and leave at least one empty hole row (5 mm) between those nets and
everything else. The IM06GR is gull-wing SMD: it goes on its back (dead-bug) with wired leads. **The layout (both
board sides, every hole, the relay's leads) and the checks before power: `relay_board_perfboard/README.md`**; it
keeps two empty holes (5.08 mm) around those nets.

## The amplifier

- Solder the AD8429BRZ in the DUT place, the 0.62 Ω in R1 (the RG pads). Leave W1 soldered (REF = GND).
- Power: Patrick's J2 pin 1 (+5 V) to +VS, pin 3 (-5 V) to -VS, pin 2 (isolated 0 V) to GND.
- OUTPUT -> 330 Ω -> node -> 150 nF to the REF test pin (the 82RZ's GND through W1); node -> bus pin 9, twisted
  with an AGND wire from the REF test pin to bus pin 8 or 10. That AGND wire is the only tie of Patrick's 0 V to the
  stack: the acquisition board's R17 joins it to GND.

### Where everything goes on the board

Positions as in the board photo in ADI's UG-261, with the test pins along the top. Your board may differ slightly:
match every pin by its printed name.

| Where | What it is | What you do |
|---|---|---|
| Top edge: two VS test pins, GND between them | the supplies and the board's only GND test pin | +5 V (J2 pin 1) to the pin printed +VS, -5 V (J2 pin 3) to -VS. **Read the signs on the board first**: they are too small to read in ADI's photo. J2 pin 2 (0 V) and the relay board's AGND wire to GND |
| Upper left: -IN test pin | the in-amp's - input | the relay board's -IN wire (ElectroCookie hole B-17, PCB J4-2) |
| Lower left: +IN test pin | the in-amp's + input | the relay board's +IN wire (ElectroCookie hole I-17, PCB J4-1) |
| Middle left: the DUT footprint | the in-amp | solder the AD8429BRZ, pin 1 (the dimple) top left |
| Left of the DUT: R1 | the gain resistor (RG) | solder the 0.62 Ω. The pads look 1206-sized in ADI's photo; check them on your board |
| Right of the DUT: W1 | the link from REF to GND | leave it soldered |
| Bottom, above the SMA outline: OUT and REF test pins | the output and its reference | the RC and the bus pair (below) |
| The SMA outline, the prototyping area | | leave empty, not used |

The relay board's AGND wire leaves from ElectroCookie hole D-18 (PCB J4-3). The three relay-board wires (+IN, -IN,
AGND) are twisted together and kept short.

**REF is the ground at the output.** The only GND test pin is at the top, between the supply pins. W1 ties REF to
it, so the REF test pin beside OUT is the nearest ground for the 150 nF and for the bus wire's return. The
AD8429's output is measured against REF too. All of this holds only while W1 stays soldered.

**The RC is soldered in the air**, with short leads:

1. the 330 Ω from the OUT test pin to a free node;
2. the 150 nF (film) from that node to the REF test pin;
3. the bus pin 9 wire on the node, the bus pin 8 or 10 wire on the REF test pin, the two twisted together.

## The stack

The acquisition board's J4 (2 x 10 male, bottom) plugs straight into the polarization board's J1 (2 x 10 socket):
bus pins 1-4, 11, 17 and 20 connect as they did through the front end. Pins 6-10 are unconnected on the
polarization board, so pin 9 and AGND (6/8/10) reach only the acquisition board.

- **Check the gap first.** Header-in-socket is roughly 11 mm; the polarization board's tallest parts (K1 G5LE, the
  screw terminals) may be taller. If they touch, use longer standoffs and a 2 x 10 stacking header (female top,
  long male tails) between J1 and J4.
- **Tapping the bus:** solder the wires for pins 8/9/10 (amp) and 12/13/18 (relay board) to the long tails of that
  stacking header, which touches neither board; or to the acquisition board's J4 joints on its top side.

## Firmware

Unchanged. The relay board is the rev E circuit with the same coil, so the checks see the simulated values
(K_XFER pickup delay 7.09 ms, transfer 18.3 ms after gate-off, a2 and d steps in their healthy windows). Run untuned
shots. `PATHA` reports `skipped=untuned` (the comparator path needs tuning); `FIT` is the measurement.

Optional, only if weak shots come back labelled `no_fid`: lower `FID_MIN_SNR` in `firmware/app/config.h` from 0.5 to
0.3. The simulated weakest case is 0.56-0.62 against 0.5. The label does not drop the frequency: `FIT` still reports it.

## Simulated performance

Untuned, LTspice on copies of `analog_frontend_rev_E.asc` (relay section, clamps and transfer kept; the in-amp output
is the signal), then the acquisition input network, aliasing at 20 kSPS and the 12-bit ADC (0.8 LSB rms, STM32G4
typical) applied in Python; field precision is the Cramér-Rao bound of `simulations/frequency-estimation` (T2* 1 s,
18,800 samples). Gates are the firmware's: seed FFT peak ≥ 20 x the in-band noise, fitted amp / residual rms ≥ 0.5.

| Option | Nominal FID (304 nV, 50 uT): SNR / seed / precision | Weak corner (113 nV, 25 uT): SNR / seed / precision |
|---|---|---|
| **AD8429 G ~9,700 + 330 Ω / 150 nF (this build)** | **1.46 / 677 / 0.14 nT** | **0.62 / 120 / 0.37 nT** |
| AD8428 (rev E part) + same RC | 0.58 / 129 / 0.33 nT | 0.24 (fails) / 22 (marginal) / 0.81 nT |
| AD8429 G ~9,700, no RC | 0.31 (fails) / 96 / 0.39 nT | 0.12 (fails) / 13 (fails) / 1.0 nT |
| AD8421 G 10,000 + same RC | 0.92 / 202 / 0.26 nT | 0.39 (fails) / 35 / 0.69 nT |
| Rev E front end, tuned (reference) | | 0.03 nT nominal |

- Without the RC, noise from up to ~720 kHz folds into the ADC band (the acquisition board's only low-pass is
  after its buffer): about 2.7x worse precision, and the firmware's SNR gate fails.
- Monte Carlo of the fit (40 shots per case) on the build: 0.15-0.19 nT nominal, 0.34-0.38 nT weak, no fit failures,
  SNR never below 0.56.
- Spike: the in-amp inputs stay under 0.44 V during switch-off; the in-amp output saturates for a few ms there and at
  the transfer, which the acquisition board's R7 1 k + D1 (BAT54S) clamp limits to ~2 mA. By the record start
  (+60.3 ms) the leftover at the ADC input is about 1 mV, gone with a 5 ms time constant; the Monte Carlo includes it.
- Levels at the ADC: FID ~2.2 mV peak at the record start (nominal), noise ~1.5 mV rms. Hum headroom about 190 uV
  EMF at 60 Hz before the ADC clips (350 uV at the in-amp output).

## Bench checks, in order

1. 82RZ alone on ±5 V, inputs shorted to GND: OUTPUT DC within about ±0.5 V (offset x 9,700). No oscillation on a
   scope.
2. Gain, with the relay board's INP / INN wires off the 82RZ: a generator through a 10 kΩ / 1 Ω divider into +IN / -IN
   (-IN to GND; 10 mV peak at 2.1 kHz gives 1 uV), then `dry 0.05 dump` (nothing switches). The record shows a sine
   of ~7.5 mV peak (gain ~9,600 x 0.79 for the RC and the acquisition input), about 9-10 codes. **Never put a
   generator on the head terminals for `shot` or `run`: the polarizing current flows there.**
3. Relay board connected, head connected: `dry 3`, then `shot 0.05` (the shortest polarization). The `CHECK` line:
   a2 step 49-71 mV, d step 45-70 mV, pickup 2.5-12 ms.
4. `shot 3`. Expect a `FIT` with snr ~1-1.5 and a field close to the local value.

## Not checked

The 82RZ's RG pad size (a 1206 should fit; a leaded 0.62 Ω can bridge it otherwise), the stack height, hum at the
test site, the ADC's real noise, and anything on hardware.
