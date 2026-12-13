# Magnetometer firmware - STM32G474RE on the NUCLEO-G474RE

**Version:** 0.2.5 (2026-11-15: the `reve` build for the Nucleo in acquisition rev E's mirrored sockets, and a
seating check that refuses real shots when the build and the sockets disagree; 0.2.4, 2026-11-14, the console prints
readable tables, `output data` gives the key=value lines; 0.2.3, the same day, the blue B1 button starts one shot when idle; 0.2.2, the same day, pulled PB3, the GPS's PPS, up
instead of down; 0.2.1 was 2026-11-13, the console refuses words it does not know; 0.2.0 was 2026-10-22, the GPS;
0.1.0 was 2026-10-15)
**State:** written, builds clean (no warnings), tested on the PC. **Running on the NUCLEO-G474RE since 2026-11-13**
(silicon rev X, HSE crystal, self-test passes, fit 119 ms; [BRINGUP.md](BRINGUP.md) steps 1-4 and 7a). **The GPS's
sentences arrive since 2026-11-14** (step 10b, no antenna yet; SB15 removed on the Nucleo), and B1 starts and
aborts shots (0.2.3, step 8d). The line timing on an analyzer, the faults, the I_SENSE abort, the signal-generator
record, the stack, and the GPS's fix, pulse and clock are not yet checked on the bench.
The bench steps are in [BRINGUP.md](BRINGUP.md); the plan this follows is [PLAN.md](PLAN.md).

The firmware runs one shot of the instrument from a command:
1. Arm: checks (a), (a2) and (b) of the XFER readback.
2. Polarize, watching I_SENSE.
3. Switch off: checks (c) and (d).
4. Record 0.94 s of the free-induction decay at 20 kSPS together with the comparator edges.
5. Report:
   - the frequency, fitted at the Cramer-Rao bound;
   - the field in nT;
   - Path A, the comparator estimate;
   - every check's value;
   - the measured time of every step;
   - with the GPS connected: the UTC of the record, the position, and the frequencies corrected by the
     clock rate the GPS's 1 PPS measures (section "GPS").

The specification is the "Firmware timing table" in
acquisition_rev_C/README.md (an earlier revision, not in this repository). The rev E boards
([hardware/design_files/MCU_signal_aquisition/README.md](../hardware/design_files/MCU_signal_aquisition/README.md)) keep that table
without the boot step "N5_SHDN HIGH". Every number the code uses is in [app/config.h](app/config.h), with its
source.

## Quick start

```bash
powershell -ExecutionPolicy Bypass -File build.ps1
```
```bash
powershell -ExecutionPolicy Bypass -File flash.ps1
```
```bash
py -3.14 tools/mag.py term
```

`build.ps1` uses the CMake, Ninja and GNU tools inside STM32CubeCLT 1.21.0; nothing is installed. The output is
`build/release/magnetometer.elf` (also `.hex` and `.bin`). Other presets: `build.ps1 debug`,
`build.ps1 tcxo` (the TCXO in HSE bypass) and `build.ps1 reve` (the Nucleo in acquisition rev E's mirrored sockets,
section "Pins"; flash it with `flash.ps1 reve`). `flash.ps1` programs the board over its ST-LINK with
STM32_Programmer_CLI and resets it.

The console is LPUART1 on the ST-LINK virtual COM port, **115200 baud**, 8N1, lines ending in CR or LF.
At reset the board prints:

```
MAGNETOMETER firmware 0.2.5
  Clock                                       crystal (HSE)
  Reference voltage (VREF+)                   3.281 V
  Last reset                                  the reset button or the ST-LINK
  Chip revision                               X
  Watchdog                                    keeps running when a debugger halts the chip
  Pin map (this build)                        straight sockets
  Seating check (PB7, PC7)                    straight: rev F, wires or bare
Type help for the commands. Output: readable tables (output data: the lines tools/mag.py reads).
```

- **Clock** must read `crystal (HSE)` (or `TCXO (HSE bypass)`). `internal RC, 1 %` means the HSE did not start, and
  the field would then be wrong by up to 1 % (500 nT).
- **Chip revision** is read from DBGMCU_IDCODE. It says which ES0430 errata apply; `not_in_ES0430_rev9` means none
  of the errata sheet's columns covers this chip.
- **Reference voltage** outside 3.0-3.5 V is refused with a warning, and the nominal 3.250 V is used instead: every
  voltage the firmware reads depends on it, the I_SENSE trip point included.
- **Watchdog `keeps running when a debugger halts the chip`**: a release build. A debugger halt resets the board
  0.5 s later, gate off. `frozen when a debugger halts the chip (debug build)` means stepping works. **Never halt or
  step a debug build with the 12 V supply on:** the gate would stay on for as long as the core is halted.
- **Pin map** is the build's (`straight sockets`, or `rev E's mirrored sockets (reve build)`), and **Seating check**
  is what PB7 and PC7 read (section "Pins"). When they disagree the banner adds `WARN pins: ...`, BLANK2 stays low,
  and `shot`, `run` and B1 answer `ERR pins` instead of starting. `dry` still runs, and so do shots with `emu` on.

### Readable tables or key=value lines

**After every reset the console prints readable tables:** each shot as a table of its checks (what was measured,
what is needed, whether it passed), the coil current, the timing, the measurement and the GPS, in plain words.
`status`, `gps`, `config`, `selftest` and the start-up message are tables too. `output data` switches to the
key=value lines (`SHOT`, `CHECK`, `TIME`, `FIT`, `PATHA`, `STATUS` ..., section "What a shot reports"), which
`tools/mag.py` reads, and `output table` switches back. **`mag.py cmd` switches by itself**: data for its command,
tables again at the end, so a survey CSV and saved shots are unchanged. Both carry the same numbers.

### Sending commands

Run these from this folder. `mag.py` finds the ST-LINK port itself (COM9 on this laptop; `--port COMx` to choose):

```bash
py -3.14 tools/mag.py term
```
An interactive terminal: type a command and press Enter; the replies print underneath. Ctrl+C quits.

```bash
py -3.14 tools/mag.py cmd "status"
```
One command: sends it, prints the whole report, and exits (with `dump`, it also saves the record to `shots/`).

Any serial terminal also works (PuTTY, Tera Term): COM9, 115200, 8N1, no flow control. **The firmware does not echo
what you type**, so turn on local echo. Only one program can hold the port at a time: close any other terminal
first.

Safe at any time: `help`, `status`, `config`, `vref`, `selftest`, `gps`, `dry ...` (no control line moves).
**`shot`, `run`, `emu` and the blue B1 button (when idle) drive GATE_CMD and RLY_CMD for real.** `abort` stops
anything running, and so does B1 while a shot or a run is in progress.

## Pins

The NUCLEO-G474RE sits on the acquisition rev E carrier; the carrier's J2 takes the Nucleo's CN7 and its J1 takes
CN10 (2 x 18 sockets: the Nucleo's row 19 overhangs, unconnected), and its J4 is the stack bus on the bottom. Read
from the carrier's `.kicad_pcb` and UM2505 Table 16 on 2026-11-13. A pin change in the firmware is one line in
[bsp/board.h](bsp/board.h).

**Rev E's sockets are mirrored** (HANDOFF trap 123): in every row of J1 and J2 the Nucleo's two columns sit on each
other's pads. The tables below are what the carrier means, and what the default build drives: right on rev F, on
wires, or on a bare Nucleo. **On a rev E board, do the bodge in the rev E README ("Rev E bodge") and flash the
`reve` build.** It swaps the four outputs on J2 pads 1-4 so that each still reaches its own bus line:

| Signal | Default build | `reve` build (lands on the same carrier pad) |
|---|---|---|
| TUNE | PC10, CN7-1 | PC11, CN7-2 |
| BLANK2 | PC11, CN7-2 | PC10, CN7-1 |
| GATE_CMD | PC12, CN7-3 | PD2, CN7-4 |
| RLY_CMD | PD2, CN7-4 | PC12, CN7-3 |

The reset-on-crash code (HardFault) drives GATE_CMD and TUNE low and then RLY_CMD, by fixed register writes; it
has one version per build, and a compile-time check ties each to the pins in board.h.

**The seating check.** PB7 (CN7-21) and PC7 (CN10-19) are inputs with pull-ups. In rev E's sockets both sit on
ground pads (J2-22, J1-20) and read low; on rev F, on wires or bare, nothing touches them and both read high. One
low and one high reads `unsure`. Real shots (`shot`, `run`, B1) start only when the check matches the build;
`unsure` refuses both builds. Dry runs never move a control line and always run, and so do shots with `emu` on (the
emulator is for a bare Nucleo, where nothing reads the lines).

**CN7 (carrier J2)**

| Nucleo pin | STM32 | Signal | Dir | Carrier / bus | Idle, notes |
|---|---|---|---|---|---|
| CN7-3 | PC12 | **GATE_CMD** | out | bus 17 -> polarization board CMD_GATE (gate driver) | LOW. The line that turns the coil current on |
| CN7-4 | PD2 | **RLY_CMD** | out | bus 18 -> polarization K1 (CMD_RLY) and the relay board's K_XFER release | LOW. Falls 0.5 ms after GATE_CMD on every path |
| CN7-1 | PC10 | TUNE | out | bus 15 | LOW. Without the front-end board nothing reads it (the polarization board leaves bus 15 open) |
| CN7-2 | PC11 | BLANK2 | out | bus 16 | **HIGH at idle**, about 1 ms after reset. Without the front-end board nothing reads it |
| CN7-30 | PA1 | **I_SENSE** | analog in (ADC2) | bus 11 <- polarization board INA180, 1.000 V/A | A shot aborts above 1.6 V. **Floats without the polarization board: tie it to GND through 10 kohm** |
| CN7-34 | PB0 | **XFER_SENSE** | analog in (ADC3), then digital (EXTI0) | XFER (bus 13) through R11 100 k / R12 33 k (x 0.248); D2 BAT54S clamps to GND / 3V3D | Check (a) needs >= 2.31 V before the gate can come on |
| CN7-28 | PA0 | ADC_PIN | analog in (ADC1) | U2 (AD8605) through R8 100 ohm / C5 2.2 nF, from BP_OUT (bus 9) through C7 | The record |
| CN7-29 | PF0 | OSC_IN | - | trace to Y1's pads (Y1 not fitted) | Does not reach the MCU: SB28 is off as delivered. Matters only for a TCXO (HANDOFF item 27) |
| CN7-6 | - | E5V | power in | U4, the carrier's 12 V -> 5 V buck | Set the Nucleo's JP5 to E5V on the stack |
| CN7-16 | - | 3V3 | power out | through J3 (closed) -> 3V3D, bus 14 | The Nucleo is the 3V3D source |
| CN7-8, -19, -20, -22 | - | GND | - | GND | |

**CN10 (carrier J1)**

| Nucleo pin | STM32 | Signal | Dir | Carrier | Notes |
|---|---|---|---|---|---|
| CN10-25 | PB10 | CMP_OUT | in (TIM2_CH3, AF1) | U1 (LT1719) output | Path A edges; pulled down in the MCU for a bare Nucleo |
| CN10-9, -20, -32 | - | GND | - | GND | CN10-32 is the Nucleo's AGND, tied to GND here |

Every other morpho pin is open on the carrier.

**Bus J4 (bottom of the carrier):** 1, 3 V12 in; 2, 4, 12 GND; 6, 8, 10 AGND (to the R17 star); 9 BP_OUT in (the
amplifier's output, HANDOFF item 75); 11 I_SENSE; 13 XFER; 14 3V3D; 15 TUNE; 16 BLANK2; 17 GATE_CMD; 18 RLY_CMD;
20 3V3A out (to the polarization board's INA180). 5, 7 and 19 are open.

**Used by the firmware but not through the carrier:** PA2 / PA3 the console (LPUART1, to the ST-LINK); PA5 LD2;
PC13 B1 (one shot when idle, abort when busy); PA13 / PA14 SWD; PF0 / PF1 the X3 crystal; PA4 (CN7-32) the bench emulator, driven only by `emu`;
PB7 (CN7-21) and PC7 (CN10-19) the seating check, inputs with pull-ups (both open on rev F);
the GPS on D0 = PC5 and D3 = PB3 (section "GPS"; D3 needs SB15 removed), wired on the bench since 2026-11-14.

## Commands

| Command | Sample | What it does | Safe on a powered stack? |
|---|---|---|---|
| `help` | `help` | Lists the commands | Yes |
| `status` | `status` | Shows the firmware version, clock, reference voltage, whether it's idle or busy, the shot count, and what B1 would start | Yes |
| `config` | `config` | Prints the timing and threshold values the firmware uses | Yes |
| `vref` | `vref` | Measures the 3.3 V reference voltage again | Yes |
| `output` | `output data` | `table` (the default after a reset): readable tables. `data`: the key=value lines `mag.py` reads | Yes |
| `selftest` | `selftest` | Runs the frequency fit on three built-in test signals and prints the error and how long the fit took | Yes |
| `gps` | `gps` | Prints one line of GPS data: time, position, clock correction | Yes |
| `gps raw` | `gps raw` | Prints the next 20 messages from the GPS exactly as they arrive | Yes |
| `dry` | `dry 3 tuned` | Rehearses a whole shot (here, 3 s of polarizing) with every control line left off, then reports | Yes |
| `shot` | `shot 3 tuned` | One real measurement: polarizes the coil for 3 s, records the signal, reports the field in nT | **No: fires the coil** |
| `run` | `run 10 3 tuned gap=5` | 10 real shots, 3 s of polarizing each, 5 s apart | **No: fires the coil** |
| `abort` | `abort` | Stops a shot or run at once: gate off, relay off 0.5 ms later | Yes |
| B1 | press the blue button | Idle: one real shot with the polarization time and `tuned` of the last `shot` or `run` typed (3 s untuned after a reset), never a dump. During a shot or a run: the same as `abort` | **No when idle: fires the coil** |
| `emu` | `emu dead` | Bench test only: fakes a relay fault so you can check the firmware catches it. Needs a jumper from CN7-32 to CN7-34. `emu off` stops it | **No: use on a bare Nucleo** |

**Options you can add to `dry`, `shot` and `run`:**

| Option | Sample | Meaning |
|---|---|---|
| number of seconds | `shot 2` | How long to polarize: 0.05 to 4 s |
| `tuned` | `shot 2 tuned` | Switches the tuning circuit in while recording |
| `dump` | `shot 2 dump` | Also sends the raw recording. Use it only with `py -3.14 tools/mag.py cmd "shot 2 dump"`: in the console it prints garbage |
| `gap=` (run only) | `run 5 2 gap=10` | Seconds between shots (default 1) |

Type the options without brackets (`[gap=5]` is refused). **Since 0.2.1 the board refuses any word it does not
know** (`ERR unknown option: tunned ...`), a line over 95 characters and more than 10 words, and starts nothing:
before that, a misspelt `tuned` or a bracketed `gap` was silently dropped.

**Fault types for `emu`:**

| Mode | What it fakes |
|---|---|
| `none` | A healthy relay |
| `dead` | No signal from the relay at all |
| `no_release` | The relay never lets go at the start |
| `k1_stuck` | The polarization relay never switches |
| `missed` | The relay contact never closes |
| `no_pickup` | The receive relay never picks up |
| `drop` | The signal drops out during the recording |
| `rev_c` | The older board's relay timing |
| `off` | Turns the faking off |

### Bench: the relay feedback (XFER)

XFER, bus pin 13, is the relay feedback: +12 V through the polarization board's K1 NC contact (and R12 + F2) into
K_XFER's coil on the receive relay board, read on PB0 through the carrier's R11 / R12 divider (x 0.248). Every shot
checks it before and after the polarization (checks (a) to (d), in the list at the top of this file). Without it,
every shot stops at once with `reason=xfer_dead_a`, and RLY_CMD never rises.

So real feedback needs 12 V into the polarization board's J3 (its 12 V IN terminal; bus pins 1 and 3 carry it up
to the acquisition board) and the K_XFER relay board connected. The 12 V and polarization board alone pass
(a), but every shot then stops at (a2) with `no_release_step_a2`. That relay board isn't built
yet: HANDOFF item 75 says nothing is ordered.

On the bench now, without those boards: the emulator. The Nucleo's DAC on PA4 can play a healthy XFER waveform
([BRINGUP.md](BRINGUP.md) step 7b):

1. Use a bare Nucleo, not on the carrier.
2. Tie PA1 (CN7-30) to GND through 10 kohm. Left floating, it can trip the overcurrent abort.
3. Jumper PA4 (CN7-32) to PB0 (CN7-34).
4. Type `emu none`.

Then a B1 press runs a full 3 s shot. With nothing on PA0 it should end `no_fid`, because there's no signal to fit.
A second press during it is BRINGUP step 8c, abort mid-shot. `emu dead`, `emu missed` and the other modes fake each
relay fault, and `emu off` stops it.

**Only use `emu` on a bare Nucleo.** It fakes the relay feedback while `shot` drives GATE_CMD and RLY_CMD for real.
On a powered stack that would fire the coil with the real feedback check bypassed.

### In detail

| Command | Does |
|---|---|
| `shot <t_pol_s> [tuned] [dump]` | One shot. t_pol 0.05-4 s (the specification is 2-4 s). `tuned` raises TUNE from +5 ms to the end of the record. `dump` sends the raw record after the report |
| `dry <t_pol_s> [tuned] [dump]` | The whole sequence with every control line left idle. The checks are measured and logged, not enforced. Safe on a full stack |
| `run <n> <t_pol_s> [tuned] [dump] [gap=<s>]` | n shots, 1 s apart by default (gap 0-3600 s). Stops after 3 missed transfers in a row (K1's NC contact) or an abort. While a shot or a run is in progress, gaps included, `shot`, `dry` and `run` are refused: `abort` first |
| `abort` | Stops at once, keeping the gate-off -> RLY_CMD order. In a run's gap, where no shot is running, it prints `RUN stopped: abort` |
| B1 (the blue button) | Idle: prints `BUTTON shot tpol_s=<s> tuned=<0/1>` and starts one shot, as `shot <s> [tuned]` would. It repeats the last `shot` or `run` that started (one shot of a run, never its dump); `dry` and refused commands do not change it; `status` shows it as `button_tpol_s` and `button_tuned`. During a shot or a run, gaps included: `abort`. A press counts only after B1 has been released for 50 ms (`BUTTON_REARM_US`), so contact bounce cannot abort the shot it just started, and a press held through a reset does nothing. **A late press, just after a shot ends, starts a new one: type `abort` if in doubt** |
| `emu <mode>` | Bench only: DAC1 on PA4 plays XFER_SENSE. Jumper PA4 to PB0 on a bare Nucleo. Modes: `none`, `dead`, `no_release`, `k1_stuck`, `missed`, `no_pickup`, `drop`, `rev_c`, `off` |
| `selftest` | The on-board fit against three synthetic records: f error and time |
| `gps` | One `GPS` line: the current UTC and position fields, the clock measurement (`clk_ppm`, `clk_s`, `clk_age_s`), the NMEA-after-PPS delay (`lag_ms`), and the counters (`pps`, `labels`, `rmc`, `gga`, `bad_sum`, `pps_bad`, `pps_gaps`, `pps_missed`, `pps_lost`, `utc_jumps`, `dropped` ...) |
| `gps raw` | Echoes the next 20 RMC/GGA sentences as `NMEA <sentence>` lines (other sentences are dropped in the interrupt and never reach it) |
| `status`, `config`, `vref`, `help` | State; the timing constants; re-measure VREF+; the list |
| `output table` / `output data` | Readable tables (the default) or the key=value lines. `data` answers `OUTPUT data`; `mag.py cmd` sends both itself |

**Never use `emu`, `shot` or `run`, or press B1, with a stack you are not ready to polarize.** `dry` is the command for checking a
stack without moving anything.

## What a shot reports

With `output data` (what `mag.py cmd` uses): one line per kind, all `key=value`, so
[tools/mag.py](tools/mag.py) can read them. Every shot ends with `DONE id=<n>`. With `output table`, the default,
the same values come as one table per shot ending with `End of shot <n>.` (section "Readable tables or key=value
lines").

| Line | Content |
|---|---|
| `BUTTON` | Only before a shot started by B1: `BUTTON shot tpol_s=<s> tuned=<0/1>` (in tables: `B1 pressed: one shot, ...`). The shot's own lines follow |
| `SHOT` | `result`:<br>- `ok`: a usable record<br>- `invalid`: the record exists but a check failed<br>- `aborted`: stopped before or during the record<br>- `no_fid`: every check passed but the fit found no decay above the noise; this is the only way a welded or dirty K_XFER contact shows<br>`reason`: the first problem found<br>`clock`: the time-base source<br>GPS fields (`na` when unknown; section "GPS"): `utc_at` (`rec0` = record sample 0, else `gate_off` or `arm`), `utc`, `fix` (0 none, 1 GPS, 2 differential), `sats`, `hdop`, `lat`, `lon` (degrees, + north / east), `alt_m`, `spd_mps`, `cog_deg`, `pos_age_s` (how much older the position is than `utc`), `clk_ppm` (the measured clock's error; `na` = no correction applied) and `clk_s` (seconds of pulses it spans) |
| `CHECK` | (a) `a_mV`, (a2) `a2_mV`, (b) `b_mV`, I_SENSE at half and near the end of the polarization (`i_mid_mV`, `i_end_mV`; 1.000 V/A), (c) `c1..c3_mV`, (d) `d_rise_ms d_step_mV d_pick_ms d_flag`, and `watch` (XFER fell during the record). A check or reading that never ran (the shot stopped first) shows `na` |
| `TIME` | The measured time of every event in microseconds, from gate-off; from RLY_CMD if the gate never came on |
| `FIT` | `f_Hz`, `fsig_Hz`, `B_nT`, `Bsig_nT` (corrected by the GPS clock when `corr=gps`; `f_raw_Hz` is the same fit on the nominal 170 MHz, `corr=none` makes them equal), `A_mV`, `T2_s`, `noise_mV`, `snr` (amplitude at the record start / noise rms), `iters`, `ms` (fit time).<br>**`fsig_Hz` is the honest one-sigma error:** the fit's white-noise sigma (`fsig_white_Hz`) scaled by the square root of `noise_density`, the residual's measured noise density near f over a white density of the same variance (`app/noise.c`). For the chain's band-limited noise the white sigma alone is about 2x too small; the corrected one matches the real scatter within a few percent (`tests/noise`) |
| `PATHA` | Run only on tuned shots with snr >= 15 (the README rule). Gives `f_Hz` (corrected like FIT) and the mean of the rising and falling estimates against the fit, as `minus_fit_nT`. Otherwise `skipped=<why>`.<br>**Path A reads low by a fixed amount:** the comparator's hysteresis delays every crossing more as the decay shrinks. That is -0.4 to -1.3 mHz (0.01-0.03 nT) at peak/rms 19-55 with T2* 1 s, and -8.9 mHz at T2* 0.3 s, with only 4 codes of hysteresis. The board's +7 / -17 codes will read lower |
| `DUMP` ... `END` | With `dump`. A header line (counts, CRC-32, times), then the raw little-endian arrays: the record (uint16), the edges (uint32 TIM2 counts), XFER_SENSE before and after the gate (uint16). `mag.py` saves it to `shots/*.npz` and refits it with the project's Python estimator |

## GPS

A SparkFun GNSS L1/L5 Breakout NEO-F10N (GPS-24114, Digi-Key 1568-24114-ND; HANDOFF item 72) on the Nucleo's own
Arduino sockets. The Nucleo is the top of the stack: jumper wires, and **one change on the Nucleo, SB15 removed**
(below).

| NEO-F10N pin | Nucleo socket | STM32 | Notes |
|---|---|---|---|
| 5V | CN6-5 (5V) | - | the breakout's own AP2112K makes its 3.3 V: the Nucleo's 3V3 (the carrier's 3V3D) carries none of it |
| GND | CN6-6 | - | |
| TX | D0 (CN9-1) | PC5, USART1_RX, AF7 | 38400 baud 8N1, the NEO-F10N's default (`GPS_BAUD`). USART1 on D0/D1 is the Nucleo's default (SB13/SB19) |
| PPS | D3 (CN9-4) | PB3, TIM2_CH2, AF1 | rising edge at the top of each UTC second, only once the receiver has a fix. **Needs SB15 removed** and PB3 pulled up (0.2.2): see below |
| RX | D1 (CN9-2), optional | PC4, USART1_TX | **not driven**: the firmware never sends. Build with `-DMAG_GPS_TX=ON` to drive it |

**PPS must be high when the receiver powers up.** The NEO-F10N's TIMEPULSE pin is tied inside to its SAFEBOOT_N
through 1 kohm, and a low there at start-up puts it in safeboot: it then sends no NMEA at all, and its PPS LED glows
because nothing drives the pin (u-blox NEO-F10N integration manual UBXDOC-963802114 R04, 1.3.1 and 3.2.2.3). Two
things held it low on the bench (2026-11-14) and both are fixed:
- **SB15 on the Nucleo:** it joins D3/PB3 to the ST-LINK's SWO input (UM2505 Table 12), which pulls the line low.
  The ST-LINK is up before it switches on the 5 V that powers the GPS, so nothing on the STM32 side can win in time.
  **Remove SB15** (OFF: T_SWO isolated from PB3 and D3). Only SWO trace is lost, and nothing here uses it; SWD is on
  SB40/SB41. Re-bridge it with solder to get SWO back.
- **0.2.0's pull-down on PB3:** now a pull-up (0.2.2). A bare Nucleo still reads no pulses: the capture is on
  rising edges and the line sits high.

The test: with the GPS powered from the Nucleo alone, `gps` must show `rmc` and `gga` counting. If they stay at 0
after a power-up while the GPS on its own USB-C sends NMEA, the receiver started in safeboot.

**Setting it up:** the factory settings work as they are (38400 baud, every default NMEA sentence at 1 Hz: on the
bench `skipped` counts the 8 others each second). Optionally, once on a laptop over its USB-C in u-center
(SparkFun's hookup guide): **leave only RMC and GGA on UART1 at 1 Hz** (the RMC then follows its pulse by about
0.1 s, well inside the 0.7 s the firmware accepts; with every default sentence on, check `lag_ms` once there is a
fix), optionally enable L5 with the health override, and save to flash. SparkFun says to **cut the USB-TX and
USB-RX jumpers** before wiring the UART to a microcontroller, because the CH340C runs from USB power. On the bench
the jumpers were left uncut and the GPS ran from the Nucleo with its USB-C unplugged: every sentence arrived
(`bad_sum` 0). So cutting them is optional, and with them uncut u-center works over USB-C without rewiring.
Powering the GPS from the Nucleo and its USB-C at once is safe: the breakout diode-ORs its two 5 V inputs (D7, D8;
JP6 open, SparkFun schematic v10). The antenna is any active SMA GNSS antenna (L1/L5 for L5). **Keep a magnet-base antenna 10 m
or more from the sensor head** (a ~1 A m2 base magnet: ~200 nT at 1 m, ~0.2 nT at 10 m).

How it works (`app/gps.c`):
- **Sentences:** the USART1 interrupt (priority 3, like the console) assembles sentences and queues RMC and GGA,
  each with the TIM2 count of its `$`. Other sentences are counted (`skipped`) and dropped.
- **Pulses:** TIM2 channel 2 captures each PPS rising edge in the same 170 MHz count as the comparator edges and
  the sequencer. The TIM2 interrupt (priority 1) only queues the count, then runs the sequencer as before.
- **The main loop** drains both queues in time order before each `app_poll`. Pulses whose spacing is a whole number
  of seconds (within 1000 ppm of nominal, then within 20 ppm of the clock the chain has measured itself) form a
  chain; a missed pulse (up to 20 s) is bridged. Any other edge (a glitch on the wire) is counted in `pps_bad` and
  ignored, so it moves neither the clock nor the UTC; three in a row, or a gap over 20 s, start a new chain, checked
  against nominal again until it has measured the clock (an old measurement can never lock the pulses out). The
  capture filter also rejects spikes shorter than 1.5 us. **The clock** is the count difference over the last 17 pulses divided by the seconds
  between them: TIM2 counts per true second. It is applied from 4 s of pulses on, and kept 300 s after the pulses
  stop.
- **UTC:** an RMC with status A and a whole second, arriving within 0.7 s after a pulse, names that pulse's second
  (a u-blox sends an epoch's sentences after its pulse). Two such RMCs on different pulses must agree before there
  is a UTC, and one that disagrees removes it until two agree again (`utc_jumps`): a late or stray sentence costs a
  second of `utc=na`, never a wrong time. Later pulses are counted from it, and any time within 10 s of the last
  pulse gets its UTC from the measured clock (the fixed ~1.5 us filter delay is not removed).
- **The correction:** the record (TIM6 off the same clock) and the edges (TIM2) are both timed by the HSE, so every
  frequency scales by k = ticks_per_s / 170e6: `f_Hz = f_raw_Hz x k`. 1 ppm is 0.05 nT at 50 uT; the pulses measure
  the clock to about 0.003 ppm over 16 s (u-blox time pulse 30 ns rms). This also means Y1 needs only to be stable
  for seconds, not accurate (HANDOFF item 25).
- **Positions** come from the latest RMC (status A) or GGA (quality > 0) and are reported for 5 s. They are the
  antenna's position, not the head's: correct for the tow cable (layback) afterwards, with `cog_deg`.
- **With nothing connected** PC5 and PB3 are pulled up: every GPS field reads `na`, `fix=0`, and shots run
  exactly as in 0.1.0.

**A survey log:** `py -3.14 tools/mag.py cmd "run 100 3 tuned gap=0" --csv survey.csv` appends one row per shot:
UTC, position, fix, result, B_nT, Bsig_nT, f_Hz, f_raw_Hz, clk_ppm, Path A.

`B_nT` uses the shielded-proton gyromagnetic ratio for water, 42.57638474 Hz/uT (CODATA 2018). **The READMEs'
42.5775 Hz/uT is the free-proton value, 26 ppm higher: about 1.3 nT at 50 uT.**

## How it is built

```
app/   portable C: the sequencer (shot.c), the XFER checks (xfer.c), the fit (fit.c), Path A (patha.c),
       the console and reports (app.c), the readable tables (table.c), formatting (fmt.c), the XFER
       waveform model (xfer_model.c),
       the GPS: NMEA, PPS, UTC and the clock measurement (gps.c).
       No register access: the PC tests compile it unchanged.
bsp/   the board: clocks, pins, console, watchdog (board.c); ADC/DMA/timers/interrupts behind app/hw.h (hw.c);
       the bench emulator (emu.c); start-up (main.c, startup_stm32g474xx.s); the linker script.
vendor/ ST's CMSIS, device headers and LL headers from STM32Cube_FW_G4_V1.6.3, with their licences and copyright
       notices; the one change is that their "@author" lines are removed (2026-10-23).
tests/ shot/ (the sequencer on a simulated board), app/, fmt/, noise/, gps/, fit/ (the fit and Path A against the
       Python reference), tools/.
tools/ mag.py, the PC side.
```

Peripherals:

| What | How |
|---|---|
| Time base | TIM2, 32-bit, free-running at 170 MHz (wraps every 25.3 s; all times are compared by signed difference). Compare channel 1 wakes the sequencer |
| Sequencer | `shot_tick()` from the TIM2 compare interrupt. Every step is due at a fixed time from RLY_CMD rising or from gate-off. Nothing is timed on I_SENSE, and nothing uses `HAL_Delay` |
| Record | ADC1 on PA0, triggered by TIM6 TRGO at 20 kHz, DMA into 18,800 samples |
| Comparator edges | TIM2_CH3 on PB10, both edges, DMA into up to 6,144 timestamps |
| XFER_SENSE | ADC3 on PB0 at 20 kHz (640.5 cycles: a 24.8 kohm source), DMA. From check (c) to the end of the record, PB0 is a digital input with an EXTI0 falling-edge watch |
| I_SENSE | ADC2 on PA1, continuous while the gate is on. Its analog watchdog (4 consecutive conversions above 1.6 V) drops GATE_CMD from its interrupt |
| Gate guard | TIM7 one-pulse: GATE_CMD drops at t_pol + 20 ms (never more than 4.5 s) whatever the sequencer does |
| Console | LPUART1 (PA2/PA3, AF12), receive by interrupt into a ring buffer, transmit polled |
| GPS | USART1 receive on PC5 (AF7, 38400 baud), by interrupt into `gps_rx_isr`; the PPS on PB3 = TIM2_CH2 (AF1), rising edge, always captured, into `gps_pps_isr`; `gps_poll` in the main loop |
| Watchdog | IWDG, about 0.5 s, frozen while a debugger halts the core |
| Clock | 24 MHz HSE (the Nucleo's crystal X3, or a TCXO in bypass), PLL x85/6/2 = 170 MHz, range 1 boost, 4 wait states. HSI16 if the HSE does not start. The clock security system catches an HSE that stops later |

Interrupt priorities: 0 for the analog watchdog and the gate guard (they drop GATE_CMD), 1 for the sequencer and
the XFER watch (the PPS capture shares the TIM2 vector: a queue write before `shot_tick`), 3 for the console and the
GPS receive. Only one ADC converts at a time.

Memory: 66 KB of 512 KB flash (57 KB before the GPS). 66 KB of SRAM1/SRAM2 for every DMA buffer, and about 3 KB for
the GPS queues and state (68.8 KB of 96 KB in all) (record 37.6 KB, edges 24.6 KB, XFER
2.9 KB, I_SENSE 128 B). CCM SRAM holds only the stack (8 KB) and the fit's workspace (8 KB): no DMA can reach it at
0x10000000. Stack use, from the compiler's `-fstack-usage`: the deepest chain (main loop -> post-processing ->
fit) is about 2.9 KB, plus about 1 KB for three nested interrupt levels with FPU frames. That is about 4 KB of 8 KB.

## Safety design

The boards' pull-downs hold every control line low in reset. The firmware keeps it that way:
- **At start-up:** every control line is written low before it becomes an output. GPIO comes first in `main()`,
  before the clock.
- **GATE_CMD high:** happens in exactly one place, after checks (a), (a2) and (b) pass. TUNE is forced low before
  every GATE_CMD edge.
- **K1 opens cold:** RLY_CMD falls only 0.5 ms after GATE_CMD fell, on every path: normal, user abort, overcurrent,
  guard, clock failure, any other NMI, and hard fault. The coil current is zero 59-71 us after gate-off.
- **Hardware backstops:** the analog watchdog on I_SENSE and the TIM7 guard drop GATE_CMD in their own interrupts,
  above the sequencer. An abort drops the gate before it stops anything else.
- **Hang or fault:**
  - the watchdog resets a hung MCU, and the pull-downs then drop every line together, which is safe: K1 takes
    milliseconds to open;
  - a hard fault drops GATE_CMD and TUNE without touching the stack (the fault may have come from a broken
    stack), waits about 1 ms, drops RLY_CMD, then waits for the watchdog;
  - an HSE failure (NMI) aborts the shot and reports it, and no shot starts until the clock has been
    re-initialised;
  - any other NMI (flash ECC, SRAM parity) drops the gate at once, then RLY_CMD, then waits for the watchdog.
- **A debugger halt:** in a release build the watchdog keeps running while the core is halted, so a breakpoint
  during polarization resets the board 0.5 s later. A debug build freezes it so stepping works, and says so in its
  banner. **Never halt or step a debug build with the 12 V supply on.** A gate on-time limit that does not depend
  on the CPU at all would need hardware (open item 7).
- **Stopping a run:** no gate without (a) and (b); a run stops after three missed transfers in a row.

Tests: `tests/shot` runs 19 scenarios, healthy and every fault (clock failure included), against the table with
these invariants checked on each. Ten deliberately broken versions of the sequencer and the console were each
caught by the tests. An independent review of the safety paths, the timing and the register code (2026-10-15)
found no way for the gate to come on early. Its other findings are fixed:
- the debugger-halt policy above;
- the NMI and HardFault order;
- `run` gaps above 12.6 s, which wrapped;
- commands typed during a run;
- the ADC register-write rules;
- the reports of aborted shots.

## Errata handled (ES0430 rev 9)

| Erratum | What the firmware does |
|---|---|
| 2.1.2 VDIV/VSQRT cut short by a short interrupt | Lazy FPU stacking off (`FPCCR.LSPEN = 0`) |
| 2.1.3 wrong vector after a store before an interrupt return | Every handler ends with `__DSB()` |
| 2.2.7 first SRAM write after a badly timed reset | `bsp/startup_stm32g474xx.s` reads each SRAM block before anything writes |
| 2.7.9 a conversion > 1 ms after the last (or after calibration) can be wrong; 2.7.10 (rev Y) channel 0 converted instead of the requested one after ADSTP or a finished DMA | One thrown-away conversion before every capture, and before VREFINT |
| 2.7.8 (rev Z) switching an ADC's input disturbs the others | Every ADC converts one channel; only VREFINT switches ADC1's input, at idle |
| 2.7.11 one ADC disturbing another | No two ADCs ever convert at the same time |

Not applicable here: Standby with HSE bypass (2.2.5/2.2.10, no low-power modes), VREFBUF (2.8.1, the Nucleo's
reference is used), COMP (2.9.1, the LT1719 is used), the timer errata (none concerns input capture).
**ES0430 rev 9 covers silicon Z, Y and X; MB1367-D01 boards may carry revision "2", which it does not cover.**
The banner prints the revision (`silicon=`).

## Hardware facts the code relies on (checked 2026-10-15 in the documents in `docs/`)

| Fact | Value | Source |
|---|---|---|
| Record input | PA0 = ADC12_IN1 (fast channel), TT_a | DS12288 Table 12 p59 |
| I_SENSE input | PA1 = ADC12_IN2: ADC2 reads it, so ADC1 stays set for the record | DS12288 p59 |
| XFER_SENSE input | PB0 = ADC3_IN12 / ADC1_IN15 (slow channels), TT_a; VIL 0.99 V, VIH 2.31 V at 3.3 V (0.7/0.3 VDD; by design 1.23 / 1.88 V); no positive injection | DS12288 p61, Table 54 p128, Table 15 p83 |
| Comparator input | PB10 = TIM2_CH3, AF1 | DS12288 Table 13 p74 |
| Emulator output | PA4 = DAC1_OUT1 (also Arduino A2) | DS12288 p60 |
| Console | LPUART1, PA2 TX / PA3 RX, AF12, SB17/SB23 fitted; STLINK-V3E; its baud limits are in UM2448 (not here) | UM2505 Tables 10-12 p24-26 |
| LD2, B1 | PA5 active high; PC13 high when pressed (100 kohm pull-down) | UM2505 §7.6.1-7.6.2 p23 |
| GPS UART | PC5 = USART1_RX, PC4 = USART1_TX, both AF7; on Arduino D0 / D1 by default (SB19 / SB13 on), also CN10-6 (SB3) and CN10-34 (SB33) | DS12288 Table 15 p75; UM2505 Table 10 p24, Tables 12 p25-26, 15 p30-31, 16 p32-33 |
| GPS PPS | PB3 = TIM2_CH2, AF1 (JTDO/TRACESWO at reset; SWD stays on PA13/PA14); Arduino D3 = CN9-4, also CN10-31; T_SWO on SB15, **which must be removed** (section "GPS") | DS12288 Table 14 p74; UM2505 Table 12 p26, Table 15 p31 |
| HSE | X3, 24 MHz crystal (SB25/SB26 fitted). TCXO: SB28 on, SB25/SB26 off, SB24/SB27 off, logic-level input | UM2505 §7.5.1 p22, Table 12 p26 |
| VREF+ | TL1431 via JP8 [1-2]: 3.26 V nominal, no tolerance given; measured at boot from VREFINT_CAL (0x1FFF75AA, at 3.0 V, 30 C) | UM2505 §7.6.3 p24; DS12288 Table 6 p33 |
| ADC clock | CKMODE = 11 (HCLK/4 = 42.5 MHz) is the only synchronous mode within 60 MHz (52 MHz with all ADCs running) | RM0440 §21.4.3; DS12288 Table 66 p138 |
| Sampling | 640.5 cycles allows 33 kohm on a slow channel (XFER_SENSE is 24.8 kohm); VREFINT needs >= 4 us | DS12288 Table 67 p141, Table 20 p87 |
| ADC trigger | TIM6_TRGO = EXTSEL 13 on ADC1/2 and ADC3/4/5 | RM0440 Tables 166-169 p617-621 |
| DMA requests | ADC1 5, ADC2 36, ADC3 37, TIM2_CH3 58; DMAMUX channel n drives DMA1 channel n+1 | RM0440 Table 93 p420 |
| 170 MHz | Range 1 boost, 4 wait states, AHB /2 for 1 us across the switch; PLL input 2.66-16 MHz, VCO 96-344 MHz | RM0440 Table 9 p98, §7.2.7 p279 |
| CCM SRAM | 32 KB at 0x10000000, DMA only through the 0x20018000 alias | RM0440 §2.4 p88 |
| IWDG | LSI 29.5-34 kHz; prescaler /32; DBG_IWDG_STOP in DBGMCU_APB1FZR1 bit 12 | DS12288 Table 45 p122; RM0440 §35.4.2, §47.16.4 |

## Build options

| CMake variable | Default | Use |
|---|---|---|
| `MAG_HSE_BYPASS` | OFF | ON for a TCXO on OSC_IN (the `tcxo` preset). HANDOFF items 25 and 27 |
| `MAG_HSE_HZ` | 24000000 | the TCXO's frequency, if not 24 MHz (a multiple of 4 MHz) |
| `MAG_VCP_BAUD` | 115200 | try 921600 for faster dumps once the terminal shows it works |
| `MAG_GPS_TX` | OFF | ON drives USART1_TX on PC4 (D1) towards the GPS. Nothing sends on it yet |
| `MAG_REV_E_SOCKETS` | OFF | ON (the `reve` preset) for the Nucleo in acquisition rev E's mirrored sockets: TUNE / BLANK2 and GATE_CMD / RLY_CMD swapped (section "Pins") |

## Tests on the PC

```bash
make -C tests/shot run
```
```bash
make -C tests/app run
```
```bash
make -C tests/fmt run
```
```bash
make -C tests/gps run
```
```bash
py -3.14 tests/tools/test_mag.py
```
`make` and `gcc` are Cygwin's (`C:\cygwin64\bin`).

| Test | What it covers |
|---|---|
| `tests/shot` | The sequencer on a simulated board: 19 scenarios, healthy and every fault, with the safety invariants checked on each |
| `tests/app` | The console end to end: commands in, report lines out, with the fit and Path A running on a synthetic decay and its comparator edges. Also checks the units, `run` stopping after three missed transfers, the dump framing, bad commands, the readable tables, and B1 (a shot with the last settings when idle, an abort in a shot or a run's gap, the debounce). With a simulated GPS (the MCU clock 25 ppm fast): FIT and PATHA give the true frequency back, `f_raw_Hz` the nominal one, and SHOT the UTC of sample 0 to 2 us and the position; and the `gps` commands |
| `tests/gps` | `app/gps.c` alone, from the interrupt entry points: the clock measurement, the UTC label (missed pulses, glitches, gaps over 20 s, late or early RMC, a 5 Hz receiver, midnight, new year, a ddmmyy date), positions in every quadrant, no fix, stale data, a clock change, bad checksums, the queues and their counters, raw echo; and the review's cases (a stale calibration after the clock moved, a late RMC, a glitch before its pulse's RMC, a 21 s main-loop stall). Sixteen deliberately broken versions of the GPS code, run against `tests/gps` and `tests/app`, were all caught |
| `tests/fit` | The fit and Path A against `frequency_estimation.py`: 27 cases x 20 records. The C fit equals `est_fit` to 2.5e-5 of the Cramer-Rao bound at worst, with the same rms error in every case. Run with `py -3.14 tests/fit/run_fit_tests.py`, about 45 s. Details in [tests/fit/README.md](tests/fit/README.md) |
| `tests/noise` | The per-shot uncertainty against the real scatter of f, over 80 records per case. With white noise, corrected sigma / rms error = 0.98 and the density ratio 1.01. With noise band-limited to 0.8-3 kHz the white sigma alone is 2.0-2.1x too small, and the corrected one gives 0.98 and 1.03 |
| `tests/fmt` | Formatting, parsing and the dump's CRC-32 |
| `tests/tools/test_mag.py` | Replays the firmware's output, a dump included, through `tools/mag.py` on a fake serial port, and checks the `--csv` survey row | The fit and Path A tests, which compare against
`frequency_estimation.py`, are described in [tests/fit/README.md](tests/fit/README.md).

## Decisions and deviations

- **The `reve` build and the seating check (0.2.5, 2026-11-15).** Rev E's J1 and J2 are mirrored (HANDOFF trap
  123). Of the pads the carrier uses, J2 pads 1-4 carry four plain outputs, so swapping their pins in board.h
  fixes them with no cut; the other pads need the board bodge. The swap is a build option, not a console setting,
  because the HardFault handler drives the lines with fixed register writes before any setting could be read.
  Flashing the wrong build would put GATE_CMD on the relay line, so the firmware also reads where it sits (PB7 and
  PC7, which land on ground pads only in rev E's sockets) and refuses real shots on a mismatch. `tests/app` checks
  the refusal for typed shots and B1, that dry runs still run, and the banner and status lines.
- **Readable tables by default (0.2.4, 2026-11-14).** Asked for on the bench: the key=value lines with names like
  `a2_mV` or `d_pick_ms` were hard to read. The console now prints tables in plain words, with the limit each
  check needs taken from config.h. The key=value lines keep their names (the survey CSV, saved shots and
  `mag.py` depend on them) behind `output data`, which `mag.py cmd` turns on by itself. `tests/app` runs its
  old checks on the key=value lines and checks the tables separately: the same field and frequency as the data
  lines, no key=value names, no line over 100 characters, no trailing spaces.
- **B1 starts a shot (0.2.3, 2026-11-14).** Asked for on the bench: one measurement from the blue button, as `shot`
  or `run` does. Idle, a press repeats the last `shot` or `run` typed as one shot, untuned 3 s until one is typed (the
  receive path of HANDOFF item 75 is untuned), and never dumps: a dump in a terminal is binary. Busy, it still
  aborts. The press acts at once and B1 must then be released for 50 ms before the next one counts, so bounce
  cannot abort the shot just started. `tests/app` checks each case; removing the 50 ms rule, or the line that
  remembers a typed shot, makes those tests fail.
- **PB3 pulled up, SB15 removed (0.2.2, 2026-11-14).** On the bench the GPS sent nothing to D0 whenever it
  powered up with its PPS on D3, and streamed normally when PPS was connected after it started. The NEO-F10N reads
  its TIMEPULSE pin (shared with SAFEBOOT_N through 1 kohm) at start-up, and a low puts it in safeboot. 0.2.0
  pulled PB3 down, and SB15 joins PB3 to the ST-LINK's SWO input, which also pulls it low and is powered before the
  GPS. The pull-down is now a pull-up, and SB15 is removed on the bench Nucleo. With both, a cold start with
  everything wired streams RMC and GGA once a second with `bad_sum` 0. The pull-up alone did not do it (tried
  first, same day).
- **Unknown words are refused (0.2.1, 2026-11-13).** On the bench, `run 10 4 tuned dump [gap=5]` ran with the default
  1 s gap: the console ignored any word it did not know, so a typo could change a shot without a word of warning.
  `shot`, `dry` and `run` now accept only their own options, and an overlong line or more than 10 words is refused
  instead of cut. `tests/app` checks each case and that nothing starts; each of the three checks, removed on its
  own, makes those tests fail.
- **The GPS (0.2.0, 2026-10-22).** Reviewed independently the same day: nothing in it can delay the gate paths, the
  sequencer or the record DMA. Its findings were fixed: an old clock measurement could lock out every later pulse
  after a gap; one glitch or late RMC could move the UTC; the sentence queue was shorter than a dump; `mag.py`'s CSV
  had no `mode` and could reuse an earlier shot's FIT line.

- **LL and registers, not HAL.** The plan said "HAL sets the peripherals up". Every peripheral here is configured at
  register level with CMSIS names, and the LL headers are kept for reference. The timed paths needed register
  control anyway, and the code stays small (57 KB) with nothing hidden.
- **Console at 115200.** The bridge's limits are undocumented here, so this is the conservative default; a 60 KB
  dump then takes about 5 s.
- **`no_fid` result.** A record needs a fitted amplitude of at least 0.5 x the noise rms (config.h
  `FID_MIN_SNR`), as the README asks, to catch a K_XFER contact that never made. The weakest computed case
  (untuned, 25 uT) is 1.5.
- **XFER thresholds.** These are the README's 2.31 V / 0.99 V, which the datasheet confirms as the 0.7/0.3 VDD
  characterization values.
- **No "idle ADC code" at boot.** The README's boot step lists it, but nothing depends on it: the fit estimates
  each record's offset itself.
- **The I_SENSE trip needs 4 conversions in a row above 1.6 V** (about 61 us), so a single noisy sample cannot
  abort a shot.

## Open items

1. Run [BRINGUP.md](BRINGUP.md) on a Nucleo: the clock, VREF+, the self-test, the line timing on a logic analyzer,
   the emulator faults, the overcurrent abort, and the record with a signal generator.
2. Measure the fit time on the M4F (the self-test prints it). Counted from the compiled code, not measured: about
   16 M cycles (0.09 s) for a typical fit (3-6 iterations) and 89 M (0.52 s) if all 40 iterations ran. The watchdog
   is refreshed every iteration, so even that is safe.
3. Bench the relays (rev D open item 3): K1's G6S times and bounce, then put the measured numbers into
   `config.h` and `xfer_model.c`.
4. Settle the console speed from UM2448, or by trying 921600.
5. The TCXO (HANDOFF item 25): build with `tcxo` once SB28/SB25/SB26 are changed.
6. **Path A's hysteresis bias.** The acquisition README says the firmware can remove it using the fitted envelope:
   shift each edge by asin(threshold / A(t)) / (2 pi f), with the measured thresholds (+5.5 / -13.8 mV at BP_OUT).
   Path A is a cross-check, so this is a refinement.
7. **A gate on-time limit independent of the CPU** (a hardware item, from the 2026-10-15 review). Today the limit
   comes from the TIM7 interrupt and the watchdog, and in a debug build a halted core stops both. Making it
   independent of the CPU needs hardware: for example, gate the driver's input with a monostable or an RC that
   cannot stay high longer than about 4.5 s. That would be a polarization-board change.
8. **The GPS on the bench** ([BRINGUP.md](BRINGUP.md) step 10): that the RMC follows its pulse (the UTC label
   depends on it), `clk_ppm` against step 8b's generator ratio, and BP_OUT's noise with the GPS on and off.
9. **The GPS's TX line is not used.** Configuring the receiver from the firmware (UBX) would need `MAG_GPS_TX` and
   code; today it is set up once in u-center and saved to its flash.
