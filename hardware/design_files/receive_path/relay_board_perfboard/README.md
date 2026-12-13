# Relay board on the ElectroCookie board (2026-11-14)

The rev E front end's relay section built on an **ElectroCookie half-size solderable breadboard**: K1 (K_XFER),
its driver, the head TVS D7 and the input clamps. Same circuit and values as `analog_frontend_rev_E`, with
through-hole parts where rev E had SOT-23 or SOD-123 ones (`../amp_module_build.md`, "Relay board: the circuit,
node by node").

`../../tools/relay_board_electrocookie.py` holds this layout. It takes the netlist from
`relay_board_perfboard.py`, checks the layout against it and draws the two pictures below. **Result: 0 problems.**
The checks cover:

- every pin on the right net, counting the board's strips and rails;
- no two leads in one hole;
- bodies that fit their holes and don't overlap;
- no bare lead over another net's pad;
- at least two holes between the polarizing nets and any other copper.

The same circuit as a two-layer PCB: `../relay_board/README.md`.

## The board

Seen from the parts side, with the printing the right way up:

- **30 numbered rows.** In each row, holes A to E are one copper strip and F to J another, 5 holes each.
- **The channel:** three holes' width of bare board between E and F. K1 is glued there.
- **Four rails**, each one strip running the board's full length, with a hole beside every row. This layout uses
  them like this:

  | Rail | Printed | Name in this guide | Used as |
  |---|---|---|---|
  | left outer | + | LO | not used |
  | left inner | − | LA | **AGND** |
  | right inner | + | RA | **AGND** |
  | right outer | − | RG | **GND** |

  **The printed + and − mean nothing here.** Mark the rails before you start, for example with tape at both
  ends: "AG" on LA and RA, "G" on RG, "X" on LO.

**Hole names** are column letter, hyphen, row number. **D-4** is column D, row 4; the hyphen keeps it apart from
diode D4. Rail holes are named after the rail: **RA-14** is the right AGND rail's hole beside row 14.

| Parts side (top) | Solder side (bottom, mirrored) |
|---|---|
| ![Parts side](electrocookie_top.svg) | ![Solder side](electrocookie_bottom.svg) |

**How to read the pictures:**

- Colours are nets. Every strip and rail in use is tinted with its net's colour.
- Insulated wires (external wires, the relay's leads, the insulated links) have a light outline. Bare links are
  plain grey.
- On the solder side, every hole that gets solder is a white ring.

## 0. Meter the bare board first

The layout depends on how this board is wired. Check it on your board, with a meter on continuity:

| Probes on | Expect | If not |
|---|---|---|
| A-1 and E-1 | 0 Ω | the strips are not A-E: stop |
| E-1 and F-1 | open | the channel is bridged: stop |
| A-1 and A-2 | open | rows are joined: stop |
| each rail's row-1 hole and its row-30 hole | 0 Ω | a split rail: join its halves with a wire under the board |
| **LA and RG** | **open** | **stop and ask**: it would short AGND to GND |
| LA and RA | open or 0 Ω | either is fine (the board joins them through row 18) |
| LA and LO, RA and RG | open | stop |
| any rail and A-1 or J-1 | open | stop |

**Rail spacing:** the layout puts the inner rails about 7.1 mm (2.8 holes) outside columns A and J. That figure
came from a photo. Check it with a caliper, from the centre of a J hole to the centre of the RA hole in the same
row. Eight diodes and R28, R29 reach the rails. The 1N4007s need at least 6.7 mm, so anything from 6.8 mm up works.

## What you need

- **Parts:** the relay-board lines of `../amp_module_digikey.csv`:
  - K1, Q1, Q2
  - twelve 1N4148, four 1N4007
  - D10, D11, D7
  - R26, R2/R5, R4/R13, R27 to R31
  - C34
- **Board:** an ElectroCookie half-size solderable breadboard.
- **Wire:**
  - insulated 22 AWG stranded, rated 300 V or more: the head, the polarization link, relay pins 2, 3, 6 and 7;
  - thin insulated wire (26-28 AWG): the other relay pins, the insulated links, the bus and 82RZ wires;
  - bare tinned wire (or lead offcuts): the bare links.
- **Other:** 1.5 mm heat-shrink, epoxy or thick double-sided foam tape for K1, a 12 V bench supply with a current
  limit, a 3.3 V source, a meter.

## 1. Find K1's pins

The IM06GR is a gull-wing SMD relay. It goes on its back (pins up), so find its pins while you can still read
the case:

1. Pin 1 is marked on the top of the case. Put a paint dot on the side next to it: the top will face the board.
2. Find the coil end. The two pins there, one on each side, are 1 and 8: about 1.03 kΩ between them.
   - Along pin 1's side from the coil end come pins 2, 3, 4 (NC, COM, NO).
   - Along the other side come 7, 6, 5 (NC, COM, NO).
   - COM to NC reads 0 Ω, COM to NO open.
3. Put 12 V on the coil, + on pin 1, through the supply's current limit. It clicks, and COM to NO reads 0 Ω.
   The coil is polarized: with + on pin 8 it does not operate. That confirms pin 1.

## 2. Build order

1. **Meter the board** (section 0) and **mark the rails**.
2. **Surface-mount resistors on top:** R2, R5, R13, R4 (1206) and R26 (2512).
   - Each one bridges two pads of neighbouring rows in one column. R26 bridges I-6 and I-8, over the empty I-7.
   - To solder: tin one pad, slide the part on, solder the other end, then reflow the first.
3. **Diodes that lie flat.** Every band position is in the parts table.
   - The 1N4148s have a black band, the 1N4007s a grey one.
   - The eight diodes that reach a rail lie across the printed row numbers. Bend their leads close to the body.
   - D1 and D6 lie across the channel.
4. **Links.**
   - Bare wire: the four links across the channel, plus A-18 to LA-18 and J-18 to RA-18.
   - Insulated wire, because it passes over other rows' or the AGND rail's holes: G-14 to G-17, D-14 to D-17,
     J-8 to RG-8, J-23 to RG-23, J-24 to RG-24.
5. **Driver.**
   - **Standing parts:** R27, D9, D10, R31, R30, D11, D8. Each one's body stands upright over the hole named in
     the table, and its other lead bends down beside it.
     - For the diodes, the band (cathode) goes at the board end.
     - R30 and D8 bridge two rows: their bent lead goes over the hole between, which stays empty.
   - **R29 and R28** lie flat from column J to the GND rail, their bodies over the AGND rail's holes RA-20 and
     RA-22. Those two holes stay empty. A sleeve of heat-shrink on the lead's rail end makes sure it never
     touches RA's pad.
   - **C34:** its leads are 5.08 mm apart. Spread them to 7.62 mm for C-21 and C-24.
   - **Q1 and Q2:** flat side toward the right-hand rails. The 2N3904BU's legs are 1.27 mm apart: spread the
     outer two to fit three holes in a column. Q2's round back hangs over the printed row numbers.
6. **D7**, across the channel from D-4 to G-4, 2-3 mm off the board, either way round. Its leads are about 1 mm
   thick. If they don't go into the holes, don't drill the plated holes: bend each lead flat and solder it onto
   the pad from the top.
7. **K1:** glue it on its back in the channel, between columns E and F, over rows 8 to 12.
   - Coil end (pins 1 and 8) toward row 1. Pin 1's side (pins 1-4) toward column F.
   - Solder the flying leads to its pins and sleeve every joint with heat-shrink.
   - Push each lead through its landing hole from the top and solder it underneath.
   - The two coil leads run straight down over K1's back, cross once just below it, and go down the channel:
     pin 1 to D-20, pin 8 to F-21.
   - Keep the leads of pins 4 and 5 side by side.
8. **External wires**, entering from the top. Tie the head and polarization wires down so a pull never lands on
   a joint: a cable tie through a corner mounting hole, or a dab of hot glue.

**The polarizing rows** are rows 4 and 6, plus the four relay leads to them. They carry 1.3 A and see the ~240 V
gate-off spike.

- Rows 3, 5 and 7 stay empty.
- 22 AWG wire only.
- No solder spikes or clippings left behind, and the flux cleaned off.

**Check for solder bridges between rows.** On this board a bridge between two rows shorts two strips, so check
every row gap you soldered on both sides. These neighbouring joints are on different nets:

C-13/C-14, D-13/D-14, E-13/E-14, F-13/F-14, G-13/G-14, H-13/H-14, A-16/A-17, B-16/B-17, I-16/I-17, J-16/J-17,
A-17/A-18, C-17/C-18, D-17/D-18, E-17/E-18, F-17/F-18, H-17/H-18, J-17/J-18, H-18/H-19, G-19/G-20, A-20/A-21,
B-20/B-21, D-20/D-21, F-20/F-21, I-20/I-21, A-21/A-22, D-21/D-22, F-21/F-22, I-21/I-22, A-22/A-23, D-22/D-23,
I-22/I-23, J-22/J-23, A-23/A-24, D-23/D-24, A-24/A-25.

### Parts

| Ref | Part | Holes | How | Job |
|---|---|---|---|---|
| **Surface-mount resistors: on top, each across two pads** | | | | |
| R2 | 47 Ω anti-surge, 1206 | H-13, H-14 | across the two pads | SENSE_P to INP |
| R5 | 47 Ω anti-surge, 1206 | C-13, C-14 | across the two pads | SENSE_N to INN |
| R13 | 10.0 kΩ 0.1 %, 1206 | H-17, H-18 | across the two pads | INP bias to AGND |
| R4 | 10.0 kΩ 0.1 %, 1206 | C-17, C-18 | across the two pads | INN bias to AGND |
| R26 | 10 kΩ 2 W, 2512 | I-6, I-8 | across the two pads (over the empty hole between) | drains POL_P to GND |
| **Glass diodes lying flat (DO-35): the black band is the cathode** | | | | |
| D12 | 1N4148 | G-10 (band), G-13 | band at G-10 | SENSE_P clamp |
| D13 | 1N4148 | RA-10 (band), J-10 | band at RA-10; over the printed row number | SENSE_P clamp |
| D15 | 1N4148 | I-13 (band), I-16 | band at I-13 | SENSE_P clamp |
| D14 | 1N4148 | J-16 (band), RA-16 | band at J-16; over the printed row number | SENSE_P clamp |
| D16 | 1N4148 | D-10 (band), D-13 | band at D-10 | SENSE_N clamp |
| D17 | 1N4148 | LA-10 (band), A-10 | band at LA-10; over the printed row number | SENSE_N clamp |
| D19 | 1N4148 | B-13 (band), B-16 | band at B-13 | SENSE_N clamp |
| D18 | 1N4148 | A-16 (band), LA-16 | band at A-16; over the printed row number | SENSE_N clamp |
| D1 | 1N4148 | F-14 (band), E-14 | band at F-14 | INP-INN clamp |
| D6 | 1N4148 | E-17 (band), F-17 | band at E-17 | INP-INN clamp |
| **Rectifier diodes (black, DO-41): the grey band is the cathode** | | | | |
| D3 | 1N4007 | RA-14 (band), J-14 | band at RA-14; over the printed row number | INP clamp |
| D4 | 1N4007 | J-17 (band), RA-17 | band at J-17; over the printed row number | INP clamp |
| D2 | 1N4007 | LA-14 (band), A-14 | band at LA-14; over the printed row number | INN clamp |
| D5 | 1N4007 | A-17 (band), LA-17 | band at A-17; over the printed row number | INN clamp |
| **Driver: standing parts (body upright over one hole, the other lead bent down beside it)** | | | | |
| R27 | 6.8 kΩ | B-20, B-21 | body over B-20; bent lead to B-21 | pickup delay |
| D9 | 1N4148 | A-20 (band), A-21 | body over A-20, band at the board end; bent lead to A-21 | resets the delay |
| D10 | 1N5235B zener, 6.8 V | D-21 (band), D-22 | body over D-21, band at the board end; bent lead to D-22 | delay threshold |
| R31 | 100 kΩ | D-23, D-24 | body over D-24; bent lead to D-23 | Q2 base pull-down |
| R30 | 10 kΩ | B-25, B-23 | body over B-25; bent lead to B-23 (lead bent over the hole between) | RLY_CMD to Q2 |
| D11 | 1N5245B zener, 15 V | G-19 (band), G-20 | body over G-19, band at the board end; bent lead to G-20 | flyback zener |
| D8 | 1N4148 | H-19 (band), H-21 | body over H-19, band at the board end; bent lead to H-21 (lead bent over the hole between) | flyback |
| **Driver: lying parts, capacitor and transistors** | | | | |
| R29 | 10 kΩ | J-20, RG-20 | flat, over RA-20 (left empty) | XFER load |
| R28 | 100 kΩ | J-22, RG-22 | flat, over RA-22 (left empty) | Q1 base pull-down |
| C34 | 1 µF ceramic | C-21, C-24 | leads spread to three holes apart (over two empty holes) | pickup delay |
| Q2 | 2N3904 | collector A-22, base A-23, emitter A-24 | flat side toward the right-hand rails; spread the outer legs to fit three holes | holds Q1 off |
| Q1 | 2N3904 | collector I-21, base I-22, emitter I-23 | flat side toward the right-hand rails; spread the outer legs to fit three holes | coil switch |
| **Head TVS** | | | | |
| D7 | 1.5KE300CA TVS | G-4, D-4 | across the channel, either way round (bidirectional), 2-3 mm off the board | clamps the head spike |

### Links

| Net | From | To | Wire | Where |
|---|---|---|---|---|
| GND | J-8 | RG-8 | insulated wire | to the GND rail, over the AGND rail's hole |
| INP | G-14 | G-17 | insulated wire | row 14 to row 17, over the holes between |
| AGND | J-18 | RA-18 | bare wire | to the right AGND rail |
| AGND | E-18 | F-18 | bare wire | across the channel |
| INN | D-14 | D-17 | insulated wire | row 14 to row 17, over the holes between |
| AGND | A-18 | LA-18 | bare wire | to the left AGND rail |
| XFER | E-20 | F-20 | bare wire | across the channel |
| QB1 | E-22 | F-22 | bare wire | across the channel |
| GND | E-24 | F-24 | bare wire | across the channel |
| GND | J-23 | RG-23 | insulated wire | to the GND rail, over the AGND rail's hole |
| GND | J-24 | RG-24 | insulated wire | to the GND rail, over the AGND rail's hole |

### K1's flying leads

| Relay pin | Contact | Net | Lands in | Wire |
|---|---|---|---|---|
| 1 | coil + | XFER | D-20 | thin (26-28 AWG), down the channel |
| 2 | NC A | POL_P | F-6 | 22 AWG |
| 3 | COM A | HEAD_P | H-4 | 22 AWG |
| 4 | NO A | SENSE_P | F-13 | thin, kept beside pin 5's |
| 5 | NO B | SENSE_N | E-13 | thin, kept beside pin 4's |
| 6 | COM B | HEAD_N | C-4 | 22 AWG |
| 7 | NC B | POL_N | E-6 | 22 AWG |
| 8 | coil - | COIL_N | F-21 | thin (26-28 AWG), down the channel |

### External wires

| Wire | Hole | Goes to | Wire type |
|---|---|---|---|
| HEAD+ | J-4 | head cable + | 22 AWG |
| HEAD− | A-4 | head cable − | 22 AWG |
| SHIELD | LA-2 | head cable shield (sleeve it) | the shield itself |
| POL+ | J-6 | polarization board J2 pin 1 (COIL_P) | 22 AWG |
| POL− | A-6 | polarization board J2 pin 2 (COIL_N) | 22 AWG |
| XFER | I-20 | bus pin 13 | thin, twisted with GND |
| GND | RG-21 | bus pin 12 | thin, twisted with XFER |
| RLY_CMD | A-25 | bus pin 18 | thin |
| +IN | I-17 | 82RZ +IN | thin, the three twisted, short |
| −IN | B-17 | 82RZ −IN | thin, the three twisted |
| AGND | D-18 | 82RZ GND | thin, the three twisted |

## 3. Checks before power

Meter only, nothing connected, K1 at rest.

| Probes on | Expect | Proves |
|---|---|---|
| XFER (I-20) and GND (RG-21), red on XFER | about 10 kΩ | R29; no short across the driver |
| K1 pins 1 and 8 (or D-20 and F-21) | about 1.03 kΩ | the coil leads |
| HEAD+ (J-4) and POL+ (J-6) | 0 Ω | COM A to NC A |
| HEAD− (A-4) and POL− (A-6) | 0 Ω | COM B to NC B |
| HEAD+ (J-4) and GND (RG-21) | 10 kΩ | R26, through NC A |
| HEAD+ (J-4) and +IN (I-17) | open | NO A open at rest |
| HEAD+ (J-4) and HEAD− (A-4) | open | D7 blocks below 300 V |
| **GND (RG-21) and AGND (D-18)** | **open** | the two grounds never meet on this board (they meet only at R17 on the acquisition board) |
| the two AGND rails (LA-30 and RA-30) | 0 Ω | the AGND join through row 18 |
| +IN (I-17) and AGND (D-18) | 10 kΩ, a little less on some meters | R13 (the clamp diodes conduct slightly at the meter's test voltage) |
| −IN (B-17) and AGND (D-18) | the same | R4 |
| +IN (I-17) and K1 pin 4 | 47 Ω | R2 and pin 4's lead |
| −IN (B-17) and K1 pin 5 | 47 Ω | R5 and pin 5's lead |

## 4. First power, on the bench

12 V supply, current limit 50 mA: + on XFER (I-20), − on GND (RG-21). RLY_CMD (A-25) open, nothing else
connected.

| Step | Expect |
|---|---|
| Switch on | K1 clicks (pickup about 7 ms after XFER rises); about 13-14 mA |
| Meter | HEAD+ to +IN 47 Ω, HEAD− to −IN 47 Ω, HEAD+ to POL+ open |
| 3.3 V on RLY_CMD (its 0 V on GND: a second supply output or the Nucleo's 3V3) | K1 releases; about 2 mA from the 12 V; HEAD+ to POL+ 0 Ω again |
| Remove the 3.3 V | K1 picks up again |

No click: check the coil polarity (pin 1 on XFER, D-20), Q1's orientation and D10's band.

Then wire it to the 82RZ and the stack (section 5) and follow `../amp_module_build.md`, "Bench checks, in
order".

## 5. Every wire, end to end

"The bus" is the 2 x 10 stack connector: the acquisition board's J4 (on its bottom) plugged into the polarization
board's J1. Both use the same pin numbers. The 82RZ's own parts and the RC: `../amp_module_build.md`, "The
amplifier".

| Wire | From | Goes to | Connector and pin | Net there | Wire type | Notes |
|---|---|---|---|---|---|---|
| **From the relay board** | | | | | | |
| HEAD+ | J-4 | head cable | the + wire: the one that would otherwise go on the polarization board's J2 pin 1 | HEAD_P | 22 AWG | 1.3 A and the ~240 V spike |
| HEAD− | A-4 | head cable | the − wire (otherwise on J2 pin 2) | HEAD_N | 22 AWG |  |
| Shield | LA-2 | head cable | the shield | AGND | the shield, sleeved |  |
| POL+ | J-6 | polarization board | **J2 pin 1** (screw terminal, lower-left edge) | COIL_P | 22 AWG | not Patrick's J2 |
| POL− | A-6 | polarization board | **J2 pin 2** | COIL_N | 22 AWG |  |
| XFER | I-20 | the bus | **pin 13** | XFER | thin, twisted with GND | +12 V from the polarization board's K1 rest contact through R12; live whenever that K1 is released |
| GND | RG-21 | the bus | **pin 12** | GND | thin, twisted with XFER |  |
| RLY_CMD | A-25 | the bus | **pin 18** | RLY_CMD (CMD_RLY on the polarization board) | thin | driven by the Nucleo: PC12 (CN7-3) with rev E's `reve` firmware, PD2 (CN7-4) on rev F |
| +IN | I-17 | 82RZ | **+IN test pin** (lower left) | +IN | thin, the three twisted, short |  |
| −IN | B-17 | 82RZ | **−IN test pin** (upper left) | −IN | thin, the three twisted |  |
| AGND | D-18 | 82RZ | **GND test pin** (top edge, between the VS pins) | GND (= AGND) | thin, the three twisted | Patrick's 0 V goes on the same pin |
| **From the 82RZ** | | | | | | |
| +5 V | +VS or −VS pin: read the signs | Patrick's power board | **J2 pin 1** to the pin printed +VS | +5 V |  |  |
| −5 V | the other VS pin | Patrick's power board | **J2 pin 3** to the pin printed −VS | −5 V |  |  |
| 0 V | GND test pin | Patrick's power board | **J2 pin 2** | isolated 0 V (= AGND) |  |  |
| Signal | the RC node (330 Ω / 150 nF) | acquisition board | **J4 pin 9** | BP_OUT, into C7 (1 µF) | thin, twisted with the next one | check pin 9 for bridges to 7, 10, 11 |
| AGND return | REF test pin | acquisition board | **J4 pin 8** (10 also works) | AGND, to R17 (0 Ω) = the one AGND-GND join | twisted with the signal | pin 8 rather than 10: pin 10 sits next to pin 12 (GND) |
| **Not connected** | | | | | | |
| TUNE | - | nothing | bus pin 15 | TUNE |  | only the dropped rev E front end used it |
| BLANK2 | - | nothing | bus pin 16 | BLANK2 |  | same; the firmware drives it high at idle |

**Finding the pins on the bus:**

- Pin 1 is the square pad. Odd pins (1, 3 ... 19) are in one row, even pins (2, 4 ... 20) in the other, so 9 and 10
  sit side by side across the two rows.
- Solder to the J4 joints on the acquisition board's top side, or to the long tails of a stacking header between
  the two boards.
- The polarization board leaves bus pins 6 to 10, 15 and 16 open: pins 8 and 9 are used only on the acquisition
  board.
- Check for bridges before power: pin 13 (XFER, +12 V) against 11, 14 and 15; pin 9 against 7, 10 and 11.

**Two grounds, one join:**

- **AGND** is Patrick's isolated 0 V (his J2 pin 2): the 82RZ, this board's clamps and rails LA and RA, the head
  shield.
- **GND** is the battery's -: the polarization board, this board's driver and rail RG, bus pins 2, 4 and 12.
- They meet only at R17 (0 Ω) on the acquisition board, through the REF-to-bus-8 wire. Before that wire is on,
  Patrick's J2 pin 2 to the battery - reads open; with it on, about 0 Ω.

**From the stack bring-up (2026-11-15, `BRINGUP_LOG.md`):**

- **RLY_CMD:** rev E's Nucleo sockets are mirrored, so the firmware's `reve` build drives RLY_CMD from PC12 instead
  of PD2. Bus pin 18 is unchanged, and the relay feedback checks passed on the stack (pickup 7.50 ms).
- **Open: no coil current** (0.033 A on a 3 s shot). The polarizing current runs through this board: POL+ -> K1
  pin 2 (NC A) -> pin 3 (COM A) -> HEAD+ -> the head -> HEAD- -> pin 6 (COM B) -> pin 7 (NC B) -> POL-. With the
  power off and K1 at rest, the polarization board's J2 pins 1 and 2 should read about what the head reads on its
  own (low ohms). Open there means this path: HEAD+ to POL+ and HEAD- to POL- must each read 0 Ω, then the head
  cable. The bring-up log also lists bus pin 17 (GATE_CMD) to check during a shot.
- **Open: record noise** of about 113 mV rms, likely an oscillation far above 10 kHz. Keep the +IN / -IN / AGND
  trio and the bus 9 / 8 pair twisted and short, and scope the 82RZ's output.

## The earlier plain-perfboard layout

The first layout (2026-11-10), for a plain 7 x 9 cm perfboard with isolated pads, is kept:

- drawings: `perfboard_top.svg` and `perfboard_bottom.svg`;
- tool: `../../tools/relay_board_perfboard.py`, which prints its build tables with `--tables`.
