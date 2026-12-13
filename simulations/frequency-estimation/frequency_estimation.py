"""
Frequency estimation: can the digitized record deliver 1 nT (0.0426 Hz)?
Author: Grace Zongo

Monte Carlo on a synthetic ADC record:
    v[n] = A exp(-t/T2) sin(2 pi f t + phi) + noise,   fs = 20 kSPS, 1 s
noise = white Gaussian shaped by the 0.8-3 kHz band-pass (in-band density set by
the analog chain), then quantized by a 16-bit-equivalent converter (3.3 V span).

Estimators compared against the Cramer-Rao lower bound (CRLB):
  1. FFT peak + parabolic interpolation on the log magnitude (4x zero padding)
  2. nonlinear least-squares fit of a damped sinusoid (Levenberg-Marquardt, numpy only)
  3. zero-crossing timing with linear interpolation + straight-line fit (what the
     comparator path / period averaging does, but on samples)

Also: clock-accuracy table (a clock error of x ppm is a field error of x ppm).

Run:  python frequency_estimation.py        (about a minute)
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import ltspice_tools as T  # noqa: E402

FS = 20_000.0
TREC = 1.0
F_L = 2128.875            # 50 uT
HZ_PER_NT = 0.0425775
GAIN = 1e6                # 120 dB chain
EN_EMF = 2.12e-9          # V/rtHz, EMF-referred noise of the chosen front end (preamp-and-gain, var 2)
ADC_BITS = 16
ADC_SPAN = 3.3
PLOTS = os.path.join(HERE, "plots")
os.makedirs(PLOTS, exist_ok=True)
rng = np.random.default_rng(455)


def band_mask(n, fs, lo=800.0, hi=3000.0, order=8):
    """|H| of an idealised 8th-order band-pass (Butterworth-shaped skirts, flat top) on an rfft grid."""
    f = np.fft.rfftfreq(n, 1 / fs)
    f = np.maximum(f, 1e-6)
    x = (f / math.sqrt(lo * hi) - math.sqrt(lo * hi) / f) / ((hi - lo) / math.sqrt(lo * hi))
    return 1 / np.sqrt(1 + x ** order)


def make_record(A, T2, en_adc, f=F_L, phi=None, n=None, quantize=True):
    n = n or int(FS * TREC)
    t = np.arange(n) / FS
    phi = rng.uniform(0, 2 * np.pi) if phi is None else phi
    s = A * np.exp(-t / T2) * np.sin(2 * np.pi * f * t + phi)
    # white noise with one-sided density en_adc, then band-limited
    w = rng.normal(0, en_adc * math.sqrt(FS / 2), n)
    W = np.fft.rfft(w) * band_mask(n, FS)
    noise = np.fft.irfft(W, n)
    v = s + noise
    if quantize:
        lsb = ADC_SPAN / 2 ** ADC_BITS
        v = np.clip(np.round(v / lsb) * lsb, -ADC_SPAN / 2, ADC_SPAN / 2)
    return t, v


# ---------------------------------------------------------------------------
def est_fft(t, v, pad=4):
    n = len(v)
    win = np.hanning(n)
    N = pad * n
    X = np.abs(np.fft.rfft(v * win, N))
    f = np.fft.rfftfreq(N, t[1] - t[0])
    band = (f > 800) & (f < 3000)
    k = np.argmax(np.where(band, X, 0))
    a, b, c = np.log(X[k - 1:k + 2] + 1e-30)
    delta = 0.5 * (a - c) / (a - 2 * b + c)
    return f[k] + delta * (f[1] - f[0])


def model(p, t):
    A, f, ph, R, c = p
    e = np.exp(-R * t)
    return A * e * np.sin(2 * np.pi * f * t + ph) + c


def jac(p, t):
    A, f, ph, R, c = p
    e = np.exp(-R * t)
    arg = 2 * np.pi * f * t + ph
    s, co = np.sin(arg), np.cos(arg)
    return np.stack([e * s, A * e * co * 2 * np.pi * t, A * e * co, -t * A * e * s, np.ones_like(t)], axis=1)


def est_fit(t, v, f0=None, T2_0=1.0, iters=40):
    f0 = est_fft(t, v) if f0 is None else f0
    # linear solve for amplitude/phase at the seed frequency and decay
    e = np.exp(-t / T2_0)
    M = np.stack([e * np.sin(2 * np.pi * f0 * t), e * np.cos(2 * np.pi * f0 * t), np.ones_like(t)], axis=1)
    a, b, c = np.linalg.lstsq(M, v, rcond=None)[0]
    p = np.array([math.hypot(a, b), f0, math.atan2(b, a), 1 / T2_0, c])
    lam = 1e-3
    r = v - model(p, t)
    cost = r @ r
    for _ in range(iters):
        J = jac(p, t)
        JTJ = J.T @ J
        g = J.T @ r
        step = np.linalg.solve(JTJ + lam * np.diag(np.diag(JTJ)), g)
        pn = p + step
        pn[3] = max(pn[3], 1e-3)
        rn = v - model(pn, t)
        cn = rn @ rn
        if cn < cost:
            p, r, cost = pn, rn, cn
            lam = max(lam / 3, 1e-9)
            if abs(step[1]) < 1e-7:
                break
        else:
            lam *= 5
    return p[1], p


def est_zero_cross(t, v, min_amp_frac=None, T2=1.0, A=None, sigma=None):
    """Upward zero crossings (after removing the mean), linear interpolation, LS line fit.
    Only crossings while the envelope is > 3 sigma are used."""
    v = v - np.mean(v)
    idx = np.where((v[:-1] < 0) & (v[1:] >= 0))[0]
    tc = t[idx] - v[idx] * (t[idx + 1] - t[idx]) / (v[idx + 1] - v[idx])
    if A is not None and sigma is not None:
        t_stop = T2 * math.log(max(A / (3 * sigma), 1.0001))
        tc = tc[tc < t_stop]
    if len(tc) < 10:
        return float("nan"), 0
    # assign cycle numbers robustly using the FFT seed period
    f0 = est_fft(t, v)
    k = np.round((tc - tc[0]) * f0)
    slope = np.polyfit(k, tc, 1)[0]
    return 1 / slope, len(tc)


def crlb_f(A, T2, sigma, n=None):
    """CRLB on f for a damped sinusoid in white noise of per-sample std sigma (phase averaged)."""
    n = n or int(FS * TREC)
    t = np.arange(n) / FS
    out = []
    for ph in np.linspace(0, np.pi, 8, endpoint=False):
        J = jac(np.array([A, F_L, ph, 1 / T2, 0.0]), t)
        Fi = J.T @ J / sigma ** 2
        out.append(np.linalg.inv(Fi)[1, 1])
    return math.sqrt(np.mean(out))


def main():
    res = {"assumptions": {
        "fs_Hz": FS, "record_s": TREC, "f_Hz": F_L, "chain_gain": GAIN,
        "EMF_referred_noise_nV_rtHz": EN_EMF * 1e9, "ADC_bits_equiv": ADC_BITS, "ADC_span_V": ADC_SPAN}}
    en_adc = EN_EMF * GAIN                       # V/rtHz at the ADC in band
    lsb = ADC_SPAN / 2 ** ADC_BITS
    # per-sample std of the band-limited noise (for the CRLB, use the in-band density as if white)
    sigma_white = en_adc * math.sqrt(FS / 2)
    res["noise_at_adc_mV_rtHz"] = en_adc * 1e3
    res["quantization_noise_uV_rms"] = lsb / math.sqrt(12) * 1e6

    emfs_uV = [0.3, 0.5, 1.0, 1.65]              # 1.65 uV = ADC full scale at 120 dB
    T2s = [0.5, 1.0, 3.0]
    trials = 60
    table = []
    for T2 in T2s:
        for e0 in emfs_uV:
            A = e0 * 1e-6 * GAIN
            fe = {"fft": [], "fit": [], "zc": []}
            for _ in range(trials):
                t, v = make_record(A, T2, en_adc)
                fe["fft"].append(est_fft(t, v))
                fe["fit"].append(est_fit(t, v, T2_0=T2)[0])
                sig_bl = en_adc * math.sqrt(2200)
                fe["zc"].append(est_zero_cross(t, v, T2=T2, A=A, sigma=sig_bl)[0])
            row = {"T2_s": T2, "E0_uV": e0, "A_adc_V": A,
                   "crlb_Hz": crlb_f(A, T2, sigma_white)}
            for k, vals in fe.items():
                vals = np.array(vals, float)
                vals = vals[np.isfinite(vals)]
                err = vals - F_L
                row[f"{k}_bias_Hz"] = float(np.mean(err)) if len(err) else float("nan")
                row[f"{k}_std_Hz"] = float(np.std(err)) if len(err) else float("nan")
                row[f"{k}_rms_nT"] = float(np.sqrt(np.mean(err ** 2)) / HZ_PER_NT) if len(err) else float("nan")
            row["crlb_nT"] = row["crlb_Hz"] / HZ_PER_NT
            table.append(row)
            print(f"T2={T2:>3} E0={e0:>4} uV  CRLB {row['crlb_nT']:.3f} nT | fit {row['fit_rms_nT']:.3f} | "
                  f"fft {row['fft_rms_nT']:.3f} | zero-cross {row['zc_rms_nT']:.3f} nT")
    res["monte_carlo"] = table
    res["trials_per_point"] = trials

    # minimum EMF for 1 nT (CRLB and fit), by T2
    need = {}
    for T2 in T2s:
        e_grid = np.geomspace(0.02, 3, 40)
        cr = np.array([crlb_f(e * 1e-6 * GAIN, T2, sigma_white) / HZ_PER_NT for e in e_grid])
        need[str(T2)] = {"E0_uV_for_1nT_CRLB": float(np.interp(1.0, cr[::-1], e_grid[::-1])),
                         "E0_uV_for_0.1nT_CRLB": float(np.interp(0.1, cr[::-1], e_grid[::-1]))}
    res["minimum_EMF"] = need

    # clock accuracy
    res["clock_error_to_field_error_nT_at_50uT"] = {
        "HSI16 internal RC (+/-1 %)": 0.01 * 50000,
        "crystal +/-20 ppm": 20e-6 * 50000,
        "crystal +/-10 ppm": 10e-6 * 50000,
        "TCXO +/-2.5 ppm": 2.5e-6 * 50000,
        "TCXO +/-0.5 ppm": 0.5e-6 * 50000,
    }

    # frequency pulling check: does the band-pass shift the frequency of a decaying sinusoid?
    t, v = make_record(1.0, 1.0, 0.0, quantize=False)
    V = np.fft.rfft(v)
    f = np.fft.rfftfreq(len(v), 1 / FS)
    # apply the real (LTspice-verified) Chebyshev response if available
    try:
        sys.path.insert(0, os.path.join(HERE, "..", "tools"))
        import build_bandpass as BP
        vals = json.load(open(os.path.join(HERE, "..", "bandpass-filter", "section_values.json")))
        H = BP.response(f, vals)
        vf = np.fft.irfft(V * H, len(v))
        m = t > 0.05   # skip the filter start-up transient
        fb, _ = est_fit(t[m] - t[m][0], vf[m], T2_0=1.0)
        fa, _ = est_fit(t[m] - t[m][0], v[m], T2_0=1.0)
        res["bandpass_frequency_pull_mHz"] = (fb - fa) * 1e3
    except Exception as ex:  # noqa: BLE001
        res["bandpass_frequency_pull_mHz"] = f"not computed: {ex}"

    json.dump(res, open(os.path.join(HERE, "frequency_estimation_results.json"), "w"), indent=1)

    # plots
    for T2 in T2s:
        rows = [r for r in table if r["T2_s"] == T2]
        x = [r["E0_uV"] for r in rows]
        T.svg_plot(os.path.join(PLOTS, f"precision_vs_emf_T2_{T2:g}s.svg"),
                   [("CRLB", x, [r["crlb_nT"] for r in rows]),
                    ("least-squares fit", x, [r["fit_rms_nT"] for r in rows]),
                    ("FFT + interpolation", x, [r["fft_rms_nT"] for r in rows]),
                    ("zero-crossing fit", x, [r["zc_rms_nT"] for r in rows])],
                   f"Field error (rms) vs precession EMF, T2* = {T2:g} s, 1 s record",
                   "EMF amplitude at the coil (uV)", "rms field error (nT)", logx=True, logy=True,
                   hlines=[(1.0, "1 nT target")],
                   note=f"{EN_EMF*1e9:.2f} nV/rtHz EMF-referred, 120 dB gain, 20 kSPS, 16-bit, {trials} trials per point")
    print(json.dumps({k: v for k, v in res.items() if k != "monte_carlo"}, indent=1))


if __name__ == "__main__":
    main()
