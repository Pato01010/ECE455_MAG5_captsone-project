# Simulations

Design studies for the parts of the magnetometer that were built: the polarization switch's switch-off, the proton
signal from the head, and the frequency fit that the firmware runs. The board-level LTspice files for the three
stacked boards are in [LTSpice Simulations/](../LTSpice%20Simulations/).

| Folder | Open this file | What it answers |
|---|---|---|
| [polarizaiton-switch/](polarizaiton-switch/) (spelling kept) | `real_tvs_ringdown.asc` | Switch-off with the TVS clamp: clamp voltage, fall time and energy per shot; the MOSFET choice; a freewheel diode against a clamp |
| [switch-off-adiabaticity/](switch-off-adiabaticity/) | `bloch_switchoff.py` | Does the proton signal survive a fast switch-off? |
| [sensor-simulation/](sensor-simulation/) | `precession_signal.asc` | How big the proton signal is at the coil, and what tuning the coil would gain |
| [frequency-estimation/](frequency-estimation/) | `frequency_estimation.py` | How precisely a fit finds the frequency; the reference the firmware's fit is tested against |
| [tools/](tools/) | `ltspice_tools.py`, `common.py` | Helpers that the Python studies import |

Every simulation has a `.md` beside it: the question, the circuit, the values and their sources, what to plot,
expected against measured, and the model's limits.

## How to run them

- LTspice 24, installed in its default place: open a `.asc` and press Run. Every part comes from LTspice's built-in
  library; the MOSFET and TVS models are written into the files.
- Python 3 with numpy: run `python signal_estimate.py` or `python frequency_estimation.py` in its own folder.
  `bloch_switchoff.py` also reads the switch-off results of a generator script that is not in this repository, so
  read its results in `bloch_results.json`, `bloch_switchoff.md` and `plots/` instead of re-running it.
- The firmware's PC tools import `frequency-estimation/frequency_estimation.py` (the refit in
  `firmware/tools/mag.py`, and `firmware/tests/fit/`), so keep this folder at the repository root.
- LTspice `.raw` waveform files are not in the repository: run a simulation to make them.

## Read with care

The studies used a provisional 20 mH / 3 ohm coil. The head as built measures 38.4 mH and 20.2 ohm
([mechanical/water_vessels/README.md](../mechanical/water_vessels/README.md)).
