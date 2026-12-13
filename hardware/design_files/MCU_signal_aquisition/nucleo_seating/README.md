# The Nucleo on the acquisition board (rev E): mirrored sockets

**Rev E's J1 and J2 are mirrored** (HANDOFF trap 123). They use KiCad's `PinSocket_2x18` pad pattern, but the
Nucleo plugs in face up, which needs the pin-header pattern. Seated the only way it fits (ST-LINK end at pad 1, row
19, pins 37-38, outside), the rows line up but the two columns of every row are swapped: Nucleo pin 2k-1 sits on
pad 2k, and pin 2k on pad 2k-1. Rev F fixes the board (`../../acquisition_rev_F/`). On a rev E board, use the bodge
in [`../README.md`](../README.md) "Rev E bodge" and the firmware's `reve` build.

A first diagnosis on 2026-11-14, "the Nucleo seated one row off", was wrong: row 19 was already outside.

**Do not switch the 12 V on with the Nucleo in rev E's sockets until the bodge is done:** the carrier's 5 V (E5V)
sits on the Nucleo's 3.3 V VDD pin.

## What happened on 2026-11-14

The first full stack (the acquisition board's J4 straight into the polarization board's J1, the EVAL-INAMP-82RZ and
the perfboard relay board wired to the bus, the GPS, no coil).

**What it looked like:**
- Every shot, typed or from B1, stopped at the first check: "no relay feedback before the shot"
  (`xfer_dead_a`). RLY_CMD and GATE_CMD were never sent.
- The feedback reading (XFER_SENSE) stayed at 0.21-0.22 V with the 12 V off, with it on, and with the relay board
  connected.
- The coil current read about 0.125 A with no current flowing, and the GPS sent nothing.

**How it was found:**

| Step | Reading | What it showed |
|---|---|---|
| `dry 0.05`, 12 V off | XFER_SENSE 0.215 V | Taken at first for the missing 12 V |
| `dry 0.05` and two B1 shots, 12 V on | 0.211-0.218 V | No change: the reading did not depend on the bus |
| Listening at power-up | Both relays switch | The 12 V reaches K1 and bus pin 13 |
| Meter: across R11, and at the R11 / R12 junction | 8.63 V and 2.84 V | 11.47 V on bus pin 13; ratio 0.248, as designed |
| Meter: the carrier's J2 pin 34, and the Nucleo's A3 (PB0) | 2.94 V and 0 V | The signal reaches the socket but not the chip |
| Continuity from J2 pin 34 to the Nucleo's pins | Beeps to the odd column (read as PC2, CN7-35) | Only a column swap reaches an odd pin; the mirror puts VBAT (CN7-33) there |
| The board file against UM2505 (2026-11-15) | Every row's columns swapped on J1 and J2 | The mirror (trap 123) |

**Still to do on the bench (power off):** J2 pad 33 to the Nucleo's A3 should beep; J3 / pad 16 to the Nucleo's
3V3 should not.

The images:
- [`nucleo_cn7_mb1367.png`](nucleo_cn7_mb1367.png): the Nucleo's CN7 (MB1367 schematic). PB0 is CN7-34 and
  Arduino A3; CN7-33 is VBAT, CN7-35 PC2.
- [`carrier_j2_schematic.png`](carrier_j2_schematic.png): the carrier's J2 (= CN7) symbol. XFER_SENSE on pin 34,
  E5V on 6, GND on 8, 19, 20 and 22, 3V3D on 16 through J3.
- [`carrier_j2_pads_kicad.webp`](carrier_j2_pads_kicad.webp): the carrier's layout at pads 31-36 beside the
  schematic.

## Where each used pad lands

| Carrier pad | Net | Nucleo pin on it | Effect | On rev E |
|---|---|---|---|---|
| J2-1 / J2-2 | TUNE / BLANK2 | CN7-2 PC11 / CN7-1 PC10 | Swapped | Firmware `reve` build |
| J2-3 / J2-4 | GATE_CMD / RLY_CMD | CN7-4 PD2 / CN7-3 PC12 | Gate and relay swapped | Firmware `reve` build |
| J2-6 | E5V (the buck) | CN7-5 VDD | 5 V on the 3.3 V rail | Cut, wire to pad 5 |
| J2-16 | 3V3D (through J3) | CN7-15 PA14 (SWD clock) | No 3.3 V on the bus | J3's shunt off, wire to 3V3 |
| J2-28 | REC | CN7-27 PC15 | No record | Cut, wire to pad 27 |
| J2-29 | Y1's clock (Y1 not fitted) | CN7-30 PA1 | I_SENSE's input on a dead-end track | Cut the Y1 track; takes I_SENSE |
| J2-30 | I_SENSE | CN7-29 PF0 (open on the Nucleo) | Coil current reads nothing | Cut, wire to pad 29 |
| J2-34 | XFER_SENSE | CN7-33 VBAT | Check (a) never passes | Cut, wire to pad 33 |
| J1-25 | CMP_OUT | CN10-26 PB15 | No Path A edges | Cut, wire to pad 26 |
| J1-32 | GND | CN10-31 PB3 (GPS PPS) | PPS grounded: the GPS starts in safeboot | Kapton on the pin |
| J2-8, -22; J1-9, -20 | GND | BOOT0, PB7, PC10-NC, PC7 | Unused pins grounded | Leave; the firmware reads PB7 and PC7 |
| J2-19 / J2-20 | GND | CN7-20 / CN7-19, both GND | Ground still meets ground | Nothing: why the chip runs |

## Checks after the 2026-11-14 power-ups

The Nucleo sat in the mirrored sockets with the 12 V on. Before trusting it:
- **The Nucleo on its own (USB):** `status` should read a reference of about 3.28 V (`vref_mV` about 3280).
  Read 3.280 V on 2026-11-15: passed.
- **E5V, with the Nucleo off the board and the 12 V on:** about 5 V at J2 pad 6. If it reads 0 V, check F1 and U4.
- **The GPS:** with the Kapton on CN10-31, `gps` should count RMC and GGA sentences again.
