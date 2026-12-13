"""
Shared design constants for the magnetometer simulations.
Author: Grace Zongo

Coil values are COMPUTED, NOT MEASURED. Every schematic that uses them
carries the PROV note below.
"""
import json
import os

import ltspice_tools as T

# ---- coil (PROVISIONAL: computed by the sensor team, not measured) --------
COIL_L = "20m"        # 20 mH
COIL_R = 3            # 3 ohm winding resistance
COIL_CPAR = "150p"    # self-capacitance guess for 690 turns (not measured)
COIL_TURNS = 690
COIL_K = 17.3e-3      # tesla per amp at the sample
PROV = ("PROVISIONAL COIL: L = 20 mH, R = 3 ohm, Cpar = 150 pF are COMPUTED/ASSUMED, NOT MEASURED. "
        "Re-run with measured values before trusting any number.")

# ---- physics --------------------------------------------------------------
GAMMA_HZ_PER_T = 42.5775e6           # proton gamma / 2pi
B_EARTH = 50e-6
F_LARMOR = GAMMA_HZ_PER_T * B_EARTH  # 2128.875 Hz


def tvs_real_model(name):
    """1.5KE200A approximated with the standard diode model.
    VBR 200 V nominal at 1 mA; VC 274 V at IPP 5.5 A  ->  dynamic R ~ (274-200)/5.5 = 13.5 ohm.
    Cjo is an estimate for a 1500 W, 200 V die (see BOM notes)."""
    return (f".model {name} D(Is=1p N=1 BV=200 IBV=1m NBV=1 Rs=13.5 Cjo=100p "
            f"Vpk=171 type=TVS)")


def write_json(tag, data):
    os.makedirs(T.SCRATCH, exist_ok=True)
    p = os.path.join(T.SCRATCH, f"results_{tag}.json")
    old = {}
    if os.path.exists(p):
        old = json.load(open(p))
    old.update(data)
    json.dump(old, open(p, "w"), indent=1, default=str)
    return p


def load_json(tag):
    return json.load(open(os.path.join(T.SCRATCH, f"results_{tag}.json")))
