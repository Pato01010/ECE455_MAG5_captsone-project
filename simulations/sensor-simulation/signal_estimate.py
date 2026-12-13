"""
Precession-signal amplitude estimate (the E0 used by every signal simulation).
Author: Grace Zongo

Method: reciprocity. The EMF induced by a precessing moment m is
    e0 = omega * (B1 / I) * m_perp
where B1/I is the field per amp the coil makes at the sample (the same 17.3 mT/A
used for polarization, PROVISIONAL) and m_perp = M * V_sample is the total moment.

    M(tp) = M0 * (1 - exp(-tp / T1)),   M0 = N * gamma^2 * hbar^2 * Bp / (4 k T)
    Bp    = (B1 / I) * I_pol

eta lumps everything the uniform-field model ignores (field non-uniformity,
angle between coil axis and Earth field, sample not filling the coil).
"""
import json
import math
import os

HBAR = 1.054571817e-34
KB = 1.380649e-23
NA = 6.02214076e23
GAMMA = 2 * math.pi * 42.5775e6

# ---- assumptions (PROVISIONAL / typical) ----
V_SAMPLE = 500e-6          # m^3, 500 mL water (sensor team)
N_PROTON = 2 * 55.5e3 * NA  # protons per m^3 in water (55.5 mol/L, 2 H per molecule)
TEMP = 293.0               # K
T1 = 2.5                   # s, water in low field, typical 2-3 s
K_COIL = 17.3e-3           # T/A, PROVISIONAL (computed, not measured)
ETA = 0.5                  # geometry / orientation factor, assumed


def e0(i_pol=2.0, t_pol=3.0, b_earth=50e-6, eta=ETA):
    bp = K_COIL * i_pol
    m0 = N_PROTON * GAMMA ** 2 * HBAR ** 2 * bp / (4 * KB * TEMP)
    m = m0 * (1 - math.exp(-t_pol / T1))
    omega = GAMMA * b_earth
    return omega * K_COIL * m * V_SAMPLE * eta, m0, m


def main():
    rows = []
    for i in (1, 2, 3):
        for tp in (2, 4):
            for be in (25e-6, 50e-6, 65e-6):
                e, m0, m = e0(i, tp, be)
                rows.append({"I_A": i, "tp_s": tp, "B_uT": be * 1e6, "f_Hz": GAMMA * be / 2 / math.pi,
                             "M_A_per_m": m, "E0_uV_eta0.5": e * 1e6})
    base, m0, m = e0()
    out = {"E0_nominal_uV (2 A, 3 s, 50 uT, eta 0.5)": base * 1e6,
           "E0_uniform_ideal_uV (eta 1)": e0(eta=1)[0] * 1e6,
           "polarization_gain_vs_earth_field": K_COIL * 2 / 50e-6,
           "table": rows}
    here = os.path.dirname(os.path.abspath(__file__))
    json.dump(out, open(os.path.join(here, "signal_estimate_results.json"), "w"), indent=1)
    print(f"nominal E0 = {base*1e6:.2f} uV peak (eta = {ETA}); ideal uniform = {e0(eta=1)[0]*1e6:.2f} uV")
    print(f"{'I':>3} {'tp':>3} {'B uT':>5} {'f Hz':>7} {'E0 uV':>7}")
    for r in rows:
        print(f"{r['I_A']:>3} {r['tp_s']:>3} {r['B_uT']:>5.0f} {r['f_Hz']:>7.1f} {r['E0_uV_eta0.5']:>7.2f}")


if __name__ == "__main__":
    main()
