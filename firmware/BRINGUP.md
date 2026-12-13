# Bring-up on the bench

**For:** firmware 0.2.5 (2026-11-15; 0.2.4, 0.2.3 and 0.2.2 2026-11-14, 0.2.1 2026-11-13, 0.2.0 2026-10-22, 0.1.0
2026-10-15). Steps 1-4 and 7a below were run on 0.2.0; 0.2.1 changes only how the console reads commands, 0.2.2 only
PB3's pull (step 10), 0.2.3 adds B1's shot (step 8d), 0.2.4 only how the console prints, and 0.2.5 adds the `reve`
build and the seating check (step 9). Fill in the "Result"
column as each step is done, with the date.

**The expected lines below are the key=value lines** (`SHOT`, `CHECK`, `TIME` ...). Since 0.2.4 the console prints
readable tables instead, with the same values in plain words: type `output data` in the terminal to see these
lines, `output table` to go back. `mag.py cmd` always gets the lines.

Everything up to step 8 runs on a **bare NUCLEO-G474RE: no carrier, no stack**. Step 9 is the first time the
firmware meets the boards. Step 10 is the GPS: on the bare Nucleo any time after step 4, and once more on the stack.

Bench kit:
- the Nucleo and its USB cable;
- a logic analyzer or a four-channel scope;
- a signal generator with a TTL/sync output;
- a 10 kohm pot;
- jumper wires.

Commands are typed in `py -3.14 tools/mag.py term` (115200 baud), or sent one at a time with
`py -3.14 tools/mag.py cmd "<command>"`.

Pins used on the bare Nucleo, all on the morpho connector CN7:

| Signal | Pin | Morpho |
|---|---|---|
| TUNE | PC10 | CN7-1 |
| BLANK2 | PC11 | CN7-2 |
| GATE_CMD | PC12 | CN7-3 |
| RLY_CMD | PD2 | CN7-4 |
| ADC_PIN | PA0 | CN7-28 |
| I_SENSE | PA1 | CN7-30 |
| emulator out | PA4 | CN7-32 |
| XFER_SENSE | PB0 | CN7-34 |
| CMP_OUT | PB10 | CN10-25 |

GND is on CN7-8, -19, -20 and others.

**On a bare Nucleo, tie PA1 (I_SENSE, CN7-30) to GND through 10 kohm, or to the pot of step 8a.** Left floating, it
can read above 1.6 V and abort a shot as `overcurrent` at random. Dry runs are immune: they never arm the trip.

**Debugging:** a release build lets the watchdog run while a debugger halts the core, so a breakpoint resets the
board after 0.5 s. A debug build (`build.ps1 debug`) freezes it and says so in its banner. **Never halt or step a
debug build with the 12 V supply connected.**

| # | Step | Expected | Result |
|---|---|---|---|
| 1 | `build.ps1`, then `flash.ps1` | Builds clean; STM32_Programmer_CLI verifies and resets | **2026-11-13: done.** Clean rebuild, 0 warnings: 65,852 B flash, 68,768 B RAM, 16 KB CCM. Programmed over the ST-LINK (STLINK-V3, firmware V3J16M9, SN ...3834, COM9), "Download verified successfully", reset. The host tests (shot, app, fmt, gps, noise) passed the same day |
| 2 | Open the terminal; press the black reset button | `MAGNETOMETER fw=0.2.0 clock=HSE_crystal vref_mV=... reset=reset-pin silicon=... watchdog=runs_when_halted`. Since 0.2.4 a table: `MAGNETOMETER firmware 0.2.4`, then Clock `crystal (HSE)`, Reference voltage, Last reset, Chip revision, Watchdog. `clock=HSI_1pct` means the HSE did not start (check X3, SB25, SB26). Note vref_mV: about 3260 (3250-3270 expected, HANDOFF item 26) | **2026-11-13:** `clock=HSE_crystal vref_mV=3282 reset=reset-pin silicon=X watchdog=runs_when_halted` (reset from the ST-LINK's hardware reset). VREF+ reads 3282 mV, about 20 mV above the expected range: accepted (inside 3000-3500, and every reading uses the measured value). A meter on CN10-7 (VREFP) would confirm it. The programmer's "Voltage 4.93 V" is the board's 5 V rail (T_VCC = 5 V through R12 2.7 k / R16 4.7 k, MB1367-D01 p7), not VDD |
| 3 | Note the `silicon` field of the banner | Z, Y or X. `not_in_ES0430_rev9` means no column of the errata sheet covers this chip: get a newer ES0430 | **2026-11-13: X** (Device ID 0x469, "Rev X"). ES0430 rev 9 covers it |
| 4 | `selftest` | Three `SELFTEST` lines: snr=0 gives err_mHz about 0.000; snr=31.6 and 6.7 give an error of a few fsig_mHz at most. `ms` is the fit time on the M4F: write it down (estimate 160 ms) | **2026-11-13: pass.** err_mHz -0.001 / 0.355 / 2.189 against fsig_mHz 0.004 / 0.312 / 1.454 (1.1 and 1.5 sigma), 3 iterations each, **ms=119** |
| 5 | Logic analyzer on CN7-1/-2/-3/-4; power-cycle the board, then reset it, then flash it again | GATE_CMD, RLY_CMD and TUNE stay low through all three, with no glitch. BLANK2 goes high about 1 ms after reset (idle) | |
| 6 | `shot 0.05` with nothing on PB0 | `result=aborted reason=xfer_dead_a`, and RLY_CMD never rises. The board refuses to shoot without XFER | **2026-11-14, reports only (no analyzer), run as step 8d's B1 shot (3 s untuned, the same path):** `result=aborted reason=xfer_dead_a`, `a_mV=78`; `TIME from=rly_planned`, so RLY_CMD never rose |
| 7a | `dry 3 tuned` | Nothing moves on the analyzer. The `TIME` line gives the planned times as measured: rly_off_us 500, tune_on_us 5000, blank2_off_us 45000, rec0_us about 60052, rec_end_us about 1001000, tpol_us 3000000 | **2026-11-13, times only (no analyzer on the lines):** rly_off_us 501, tune_on_us 5001, blank2_off_us 45001, rec0_us 60056, rec_end_us 1001002, tpol_us 3000001; n_rec 18800, n_edges 0. CHECK a_mV 210, b_mV 191, i_mid_mV 125: nothing was driving XFER or I_SENSE |
| 7b | Jumper PA4 (CN7-32) to PB0 (CN7-34); `emu none`; `shot 3 tuned` | On the analyzer:<br>- RLY_CMD rises 2 ms after the command; GATE_CMD 30 ms later, for 3.000 s<br>- RLY_CMD falls 0.5 ms after GATE_CMD; TUNE rises at +5 ms<br>- BLANK2 falls at +45 ms; TUNE and BLANK2 return at +1.001 s<br>Reports:<br>- `CHECK`: a_mV about 2900, a2_mV about +61, b_mV about 200-300, c1..c3 about 2900, d_step_mV about 57, d_pick_ms about 7.7<br>- `SHOT`: result=no_fid with nothing on PA0 (correct: no decay was recorded) | |
| 7c | `emu dead`, `emu no_release`, `emu k1_stuck`, `emu missed`, `emu no_pickup`, `emu drop` (one `shot 0.2` each) and `emu rev_c` | Reasons, in order:<br>- dead: xfer_dead_a<br>- no_release: no_release_step_a2, with RLY_CMD falling 1.1 ms after it rose<br>- k1_stuck: k1_not_operated_b at 25.1 ms; GATE_CMD never rises<br>- missed: missed_transfer_c<br>- no_pickup: no_pickup_d<br>- drop: xfer_dropped<br>- rev_c: like `none`, with d_pick_ms about 9.5 | |
| 7d | `emu none`; `run 5 0.2` with PB0 unplugged after shot 2 | The run continues, then stops: "RUN stopped: shot aborted" | |
| 8a | Pot between 3V3 and GND, wiper into PA1 (CN7-30) set near 1.2 V; `emu none`; `shot 3`; turn the pot past 1.6 V during the 3 s | GATE_CMD falls within about 0.1 ms of the crossing; RLY_CMD falls 0.5 ms later; `result=aborted reason=overcurrent`. With the pot below 1.0 V the shot completes and `i_end_mV` shows the reading | |
| 8b | Signal generator, sine, 2.128875 kHz, 1 Vpp around 1.6 V, into PA0 (CN7-28); its TTL sync into PB10 (CN10-25); `emu none`; `shot 0.2 tuned dump` | `FIT` f_Hz equals the generator frequency to within the clock's error, with status=-4 and T2_s 1000: a steady sine pins the decay at its floor, which is right for a generator, and so `SHOT` says no_fid. `PATHA` still runs and agrees with `FIT` to a few mHz. `mag.py` saves the dump and its Python refit agrees with the firmware's f to a small fraction of fsig. **The ratio firmware / generator is the Nucleo crystal's error in ppm: compare it with a counter-checked or GPS-locked generator** (HANDOFF item 2). Without the GPS connected, `FIT` says `corr=none` and `f_raw_Hz` equals `f_Hz` | |
| 8c | B1 during a 3 s shot | GATE_CMD falls at once; RLY_CMD 0.5 ms later; `reason=user_abort` | |
| 8d | Nothing on PB0, `emu off`. Press B1 once; then `dry 4` and press B1 during it | First press: `BUTTON shot tpol_s=3.000 tuned=0`, then one shot that stops at once with `reason=xfer_dead_a` (RLY_CMD never rises), and only one even if B1 is held or bounces. During the dry shot: `ABORT requested`, `reason=user_abort`, and no `BUTTON` line. After `shot 0.05 tuned`, `status` says `button_tpol_s=0.050 button_tuned=1` | **2026-11-14, passes on 0.2.3** (GPS wired, nothing on PB0): one press gave `BUTTON shot tpol_s=3.000 tuned=0` and one shot only, `SHOT id=2 ... result=aborted reason=xfer_dead_a`. A press 3.7 s into `dry 4`: `ABORT requested`, `SHOT id=3 mode=dry ... reason=user_abort`, `rly_off_us=501`, no `BUTTON` line. The `status` part after a typed shot is checked in `tests/app` only (no `shot` typed on the bench) |
| 9 | Only on rev E boards with XFER on bus pin 13 and the J4 continuity checks done (acquisition rev E README, open item 2). **Rev E's J1 and J2 are mirrored (HANDOFF trap 123): do the bodge in the acquisition rev E README ("Rev E bodge"; J3's shunt comes off), JP5 to E5V, the Nucleo seated with row 19 (pins 37-38) outside the sockets, and flash `flash.ps1 reve`.** The banner must read `Pin map (this build)  rev E's mirrored sockets (reve build)` and `Seating check (PB7, PC7)  in rev E's mirrored sockets`, with no `WARN pins`. First `dry 3 tuned`, then one `shot 2` | `dry`: (a) reads HIGH on the real XFER. Then the bench list: K1 operate/release/bounce, the (a2) step, K_XFER pickup, the BLANK2 transient, the first FID untuned | **2026-11-14, a first look on 0.2.4 with the 12 V off** (the acquisition board's J4 straight into the polarization board's J1, no coil, no receive relay board, the Nucleo on USB): `dry 0.05`: XFER_SENSE 0.215 V where (a) needs 2.31 V; the dry times were right. `shot 0.05`: STOPPED, "no relay feedback before the shot" (`xfer_dead_a`), so RLY_CMD and GATE_CMD were never sent: right with no 12 V. I_SENSE read 0.127 A in the dry run, with the polarization board unpowered. **Rerun with the 12 V switched on:** `dry 0.05` read the same (0.211 V, I_SENSE 0.125 A), and so did two B1 shots with every board connected (0.216 and 0.218 V). **Cause: rev E's sockets are mirrored** (trap 123; first taken on 2026-11-14 for a Nucleo seated one row off, which was wrong). The 12 V and both relays were fine (11.47 V on bus pin 13, 2.94 V at the carrier's J2 pin 34), but PB0 (A3) read 0 V: pad 34 sits under VBAT. Do the bodge and the `reve` build, run the checks in acquisition rev E `nucleo_seating/README.md`, then this step again |

### Step 10: the GPS (HANDOFF item 72)

Kit: the SparkFun NEO-F10N breakout, an active SMA GNSS antenna with a view of the sky (a window works, slowly), a
laptop with u-center. Wiring, as in README "GPS": 5V to CN6-5, GND to CN6-6, the GPS's TX to D0 (CN9-1), PPS to D3
(CN9-4). D1 stays unconnected. **SB15 must be removed on the Nucleo, and the firmware must be 0.2.2 or later:**
otherwise D3 is low when the GPS powers up and it starts in safeboot, sending nothing (README "GPS").

| # | Step | Expected | Result |
|---|---|---|---|
| 10a | Before wiring: the breakout alone on USB-C in u-center. Wait for a fix. Leave only RMC and GGA on UART1 at 1 Hz (recommended); optionally enable L5 and its health override. Save to flash. Then cut the USB-TX and USB-RX jumpers | A 3D fix; the PPS LED blinks once a second; 38400 baud on UART1 | **2026-11-14: skipped; factory settings kept, jumpers not cut.** On USB-C alone (COM10, 38400) it sent RMC, VTG, GGA, 3 GSA, 3 GSV and GLL once a second, all empty: no antenna yet. Both choices work (README "GPS") |
| 10b | Wire it to the Nucleo; `gps` twice, a few seconds apart | `rmc` and `gga` go up by one a second; `bad_sum` 0, `dropped` 0, `too_long` 0. Within a minute: `fix=1`, `sats` 4 or more, `lat`/`lon` where you are | **2026-11-14, first half passes, on 0.2.2 with SB15 removed:** after a cold start with all four wires, `rmc`/`gga` 88 then 103 about 15 s later; `bad_sum` 0, `dropped` 0, `too_long` 0; `skipped` 8 a second (the other default sentences); `sats=0 hdop=99.99`. **The fix is still to check: no antenna yet.** On 0.2.1 with SB15 fitted, nothing arrived after any power-up with PPS on D3 (D0 never toggled): the receiver had started in safeboot (README "GPS", "Decisions") |
| 10c | `gps` after 20 s with a fix | `pps` counting, `pps_bad` 0, `clk_s=16`, `clk_ppm` = the Nucleo crystal's error (write it down), `lag_ms` about 100 with only RMC and GGA on (it must stay below 700, or no UTC), `labels` counting, `utc_jumps` 0. `utc` within a second of a phone's clock | |
| 10d | Logic analyzer on D3 (PPS) and D0 (the GPS's TX), decoding the UART at 38400 | **Each RMC starts after the pulse of the second it names**, and the pulse-to-`$GNRMC` delay equals `lag_ms`. If an RMC came before its pulse, `utc` would be one second late: stop and report it | |
| 10e | The generator of step 8b on PA0 / PB10; `shot 0.2 tuned` | `SHOT`: `clk_ppm` as in 10c, `utc` and the position filled in. `FIT`: `corr=gps`; `f_Hz` equals the generator to its own accuracy, and `f_raw_Hz / f_Hz - 1` = -`clk_ppm` x 1e-6. `clk_ppm` agrees with step 8b's ratio within the generator's accuracy | |
| 10f | Cover or unplug the antenna for 10 s, then restore it | After 5 s `gps` shows `fix=0` and `lat=na`; `clk_ppm` stays (kept 300 s). After it is restored: the chain restarts (`pps_gaps` or `pps_bad` may count one), `labels` resume, `utc` correct again | |
| 10g | On the stack (step 9 done): a few `dry 0.2` / record shots with the GPS powered, then unpowered | `noise_mV` in `FIT` the same within its scatter: the GPS's UART bursts and its supply current do not reach BP_OUT | |

When a measured relay time or level differs from `app/config.h` or `app/xfer_model.c`, change it there,
note the source, and re-run `make -C tests/shot run`.
