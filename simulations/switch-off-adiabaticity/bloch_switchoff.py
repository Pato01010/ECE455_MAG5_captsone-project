"""
Switch-off adiabaticity: does the switch-off actually leave a precessing signal?
Author: Grace Zongo

Integrates the lossless Bloch equation  dM/dt = gamma * M x B(t)  with
    B(t) = B_earth * z  +  k * I_coil(t) * u_p
where I_coil(t) comes straight from the LTspice runs of the polarization
switch, and u_p is the polarizing-field direction (perpendicular to the
Earth field unless stated). Relaxation (T1, T2 ~ seconds) is ignored because
the switch-off lasts milliseconds.

Output: the "retained fraction" = |M perpendicular to B_earth| / |M| after the
polarizing field is gone. 1.0 = full signal, 0 = no signal (fully adiabatic).

Run:  python bloch_switchoff.py        (needs the polarization runs first:
      python ../tools/build_polarization.py)
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import ltspice_tools as T  # noqa: E402
from common import load_json, write_json  # noqa: E402

GAMMA = 2 * math.pi * 42.5775e6      # rad/s/T
B_E = 50e-6                          # T, Earth field magnitude used here
K_COIL = 17.3e-3                     # T/A at the sample, PROVISIONAL (computed)
PLOTS = os.path.join(HERE, "plots")
os.makedirs(PLOTS, exist_ok=True)


def precess(t, I, angle_deg=90.0, max_rot=0.3, max_dir=0.002):
    """Integrate M through the current waveform I(t). Returns (retained fraction, steps).
    angle_deg: angle between the polarizing field and the Earth field.
    Each step is an exact rotation about the field at the step midpoint; the step is
    limited so the precession angle is <= max_rot and the field changes by <= max_dir (relative)."""
    a = math.radians(angle_deg)
    ux, uz = math.sin(a), math.cos(a)
    t = [float(v) for v in t]
    I = [float(v) for v in I]
    kb = K_COIL
    bx, bz = kb * I[0] * ux, B_E + kb * I[0] * uz
    nb = math.hypot(bx, bz)
    Mx, My, Mz = bx / nb, 0.0, bz / nb
    tt, t_end, idx, n, steps = t[0], t[-1], 0, len(t), 0
    while tt < t_end:
        while idx < n - 2 and t[idx + 1] <= tt:
            idx += 1
        t0, t1 = t[idx], t[idx + 1]
        slope = 0.0 if t1 == t0 else (I[idx + 1] - I[idx]) / (t1 - t0)
        i_now = I[idx] + slope * (tt - t0)
        Bmag = math.hypot(kb * i_now * ux, B_E + kb * i_now * uz)
        dt = max_rot / (GAMMA * Bmag)
        if slope:
            dt = min(dt, max_dir * Bmag / abs(kb * slope))
        dt = min(dt, t1 - tt if t1 > tt else 1e-12, t_end - tt)
        dt = max(dt, 1e-13)
        im = I[idx] + slope * (tt + 0.5 * dt - t0)
        Bx, Bz = kb * im * ux, B_E + kb * im * uz
        b = math.hypot(Bx, Bz)
        nx, nz = Bx / b, Bz / b
        th = -GAMMA * b * dt
        c, s_ = math.cos(th), math.sin(th)
        # Rodrigues rotation about n = (nx, 0, nz)
        cx, cy, cz = -nz * My, nz * Mx - nx * Mz, nx * My      # n x M
        d = nx * Mx + nz * Mz
        Mx, My, Mz = (Mx * c + cx * s_ + nx * d * (1 - c),
                      My * c + cy * s_,
                      Mz * c + cz * s_ + nz * d * (1 - c))
        tt += dt
        steps += 1
    # after the field is gone, precession about z conserves |M_perp|
    return math.hypot(Mx, My), steps


def ramp(I0, T, pad=2e-3, n=4000):
    t = np.concatenate([[0.0], np.linspace(1e-6, 1e-6 + T, n), [1e-6 + T + pad]])
    I = np.concatenate([[I0], np.linspace(I0, 0, n), [0.0]])
    return t, I


def expo(I0, tau, span=12):
    t = np.concatenate([[0.0], np.geomspace(1e-9, span * tau, 6000)])
    I = I0 * np.exp(-t / tau)
    I[0] = I0
    return t, I


def window(raw, sl, t_from, t_to, name="I(L_COIL)"):
    x = raw["x"][sl]
    y = T.col(raw, name)[sl]
    m = (x >= t_from) & (x <= t_to)
    x, y = x[m], y[m]
    keep = np.concatenate([[True], np.diff(x) > 0])
    return x[keep], y[keep]


def main():
    res = {}
    pol = load_json("polarization")

    # 1) idealised ramps: what total fall time is acceptable?
    Ts = np.geomspace(20e-6, 20e-3, 16)
    ramp_curves = {}
    for I0 in (1, 2, 3):
        ramp_curves[I0] = [precess(*ramp(I0, Tf))[0] for Tf in Ts]
    res["linear_ramp"] = {"T_s": list(Ts), **{f"I{k}A": v for k, v in ramp_curves.items()}}

    # 2) exponential decays (freewheel-diode-like): what time constant is acceptable?
    taus = np.geomspace(10e-6, 10e-3, 13)
    exp_curve = [precess(*expo(2, tau))[0] for tau in taus]
    res["exponential"] = {"tau_s": list(taus), "I2A": exp_curve}

    # 3) the actual LTspice waveforms
    raw = T.read_raw(pol["clamp_current_sweep.asc"]["raw"])
    sw = os.path.join(HERE, "..", "polarizaiton-switch")
    labels = [(int(d["vcl"]), int(d["ipol"])) for d in T.steps_for(os.path.join(sw, "clamp_current_sweep.asc"))]
    sweep = {}
    for sl, (Vcl, I0) in zip(T.step_slices(raw), labels):
        t, I = window(raw, sl, 0.0599, 0.064)
        r, n = precess(t, I)
        sweep[f"{Vcl}V_{I0}A"] = r
    res["clamp_sweep"] = sweep

    raw = T.read_raw(pol["real_tvs_ringdown.asc"]["raw"])
    ring = {}
    rl = [(int(d["snub"]), int(d["ipol"])) for d in T.steps_for(os.path.join(sw, "real_tvs_ringdown.asc"))]
    for sl, (snub, I0) in zip(T.step_slices(raw), rl):
        t, I = window(raw, sl, 0.0599, 0.100)
        r90, _ = precess(t, I)
        r45, _ = precess(t, I, angle_deg=45)
        ring[f"snub{snub}_{I0}A"] = {"perp": r90, "45deg": r45}
    res["real_tvs"] = ring

    # 4) the original schematic: zener vs freewheel diode (runs a scratch copy; your files are untouched)
    orig = os.path.join(HERE, "..", "polarizaiton-switch", "non_adiabatic_swtich with flywheel diode.asc")
    ro = T.run(orig, copy_back_log=False)
    rawo = T.read_raw(ro["raw"])
    orig_res = {}
    for name in ("I(L1)", "I(L2)"):
        x = rawo["x"]
        y = T.col(rawo, name)
        m = x >= 0.0199
        tx, iy = x[m], y[m]
        keep = np.concatenate([[True], np.diff(tx) > 0])
        tx, iy = tx[keep], iy[keep]
        r, n = precess(tx, iy)
        i0 = float(np.interp(0.0199, x, y))
        # time to fall to 1 % of I0
        below = np.where(iy < 0.01 * i0)[0]
        t1 = float(tx[below[0]] - 0.020) if len(below) else float("nan")
        orig_res[name] = {"I0": i0, "t_to_1pct_s": t1, "retained": r, "steps": n}
    res["original_schematic"] = orig_res
    res["original_schematic_note"] = "I(L1) = zener clamp BV=200 V, I(L2) = freewheel diode, both at ~2.4 A"

    # adiabaticity parameter at the zero crossing for reference
    res["adiabatic_parameter_note"] = ("A = (dB/dt)/(gamma*B_E^2) at the zero crossing of the polarizing field; "
                                       "A >> 1 non-adiabatic (signal kept), A << 1 adiabatic (signal lost)")
    res["A_200V_clamp"] = (K_COIL * 200 / 0.020) / (GAMMA * B_E ** 2)
    res["A_freewheel_0p7V"] = (K_COIL * 0.7 / 0.020) / (GAMMA * B_E ** 2)

    write_json("adiabatic", res)
    json.dump(res, open(os.path.join(HERE, "bloch_results.json"), "w"), indent=1)

    # plots
    T.svg_plot(os.path.join(PLOTS, "retained_vs_linear_fall_time.svg"),
               [(f"{I0} A, linear ramp to zero", Ts * 1e6, ramp_curves[I0]) for I0 in (1, 2, 3)],
               "Signal retained vs total fall time (linear current ramp, field perpendicular to Earth's)",
               "total fall time (us)", "retained fraction of M", logx=True, ylim=(0, 1.05),
               vlines=[(469.7, "one Larmor period"), (100, "100 us target")],
               note="Bloch equation, B_E = 50 uT, 17.3 mT/A (provisional coil constant)")
    T.svg_plot(os.path.join(PLOTS, "retained_vs_exponential_tau.svg"),
               [("2 A, exponential decay", taus * 1e6, exp_curve)],
               "Signal retained vs decay time constant (freewheel-style exponential switch-off)",
               "time constant tau (us)", "retained fraction of M", logx=True, ylim=(0, 1.05),
               vlines=[(469.7, "one Larmor period")],
               note="Exponential decays approach zero slowly, so the field passes B_E gently.")
    print(json.dumps(res, indent=1, default=float)[:4000])


if __name__ == "__main__":
    main()
