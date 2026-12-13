# Frequency estimation: can the ADC record deliver 1 nT?

**File:** `frequency_estimation.py` (numerical; results in `frequency_estimation_results.json`)
**Author:** Grace Zongo

## Why this simulation was added
Every other simulation checks a circuit. This one checks the requirement itself: 1 nT = 0.0426 Hz = 20 ppm, from a 1 s record of a decaying sinusoid sampled at 20 kSPS. It also shows which errors are statistical (noise) and which are systematic (the clock).

## Question it answers
For a given signal amplitude, T2* and front-end noise, what field error do three estimators give, and how does that compare with the Cramér-Rao lower bound (CRLB), the best any unbiased estimator can do?

## Model
A synthetic ADC record:

v[n] = A e^(−t/T2) sin(2π f t + φ) + noise, with f = 2128.875 Hz (50 µT), fs = 20 kSPS, 1 s long.

- **Noise:** white Gaussian with the front end's in-band density (2.12 nV/√Hz EMF-referred × 10⁶ gain = 2.12 mV/√Hz), shaped by an 8th-order 0.8–3 kHz response.
- **Quantization:** 16-bit equivalent over 3.3 V, i.e. the STM32 12-bit ADC with hardware oversampling. The 12-bit case is checked in `../full-signal-chain`.
- **Monte Carlo:** 60 trials per point, with a random phase each time.

The estimators:
1. **FFT:** Hann window, 4× zero padding, parabolic interpolation on the log magnitude.
2. **Least-squares fit:** a damped sinusoid fitted by Levenberg-Marquardt (5 parameters: A, f, φ, 1/T2, offset), seeded by the FFT estimate.
3. **Zero-crossing fit:** upward crossings with linear interpolation, then a straight-line fit of crossing time against cycle number. Crossings are only used while the envelope is above 3σ. This is Path A done on samples.

The CRLB for f is computed from the Fisher information of the damped-sinusoid model and averaged over phase.

## Inputs and where they came from
| Input | Value | Source |
|---|---|---|
| EMF-referred noise | 2.12 nV/√Hz | `../preamp-and-gain/preamp_noise.md` (chosen network) |
| Chain gain | 10⁶ | Project requirement (120 dB) |
| EMF amplitudes | 0.3, 0.5, 1.0, 1.65 µV | 1.65 µV fills the ADC at 120 dB |
| T2* | 0.5, 1, 3 s | Project spec |
| fs, record length | 20 kSPS, 1 s | Project spec |

## What to plot
- `plots/precision_vs_emf_T2_0.5s.svg`, `plots/precision_vs_emf_T2_1s.svg`, `plots/precision_vs_emf_T2_3s.svg`: rms field error against EMF for the three estimators and the CRLB, with the 1 nT line.

## Expected result
The standard result for a sinusoid is σ_f ∝ (noise/signal) · T^(−3/2) (principles reference, slide 8). At 1 µV the in-band SNR is about 17 dB (1 V peak against 100 mV rms), and a 1 s record adds about 43 dB of processing gain (Week 3 slides). So σ_f should be a few mHz, i.e. about 0.05 nT. The damped signal makes it somewhat worse than the undamped case.

## Measured result
Numerical run, 2026-09-17, 60 trials per point. Rms field error in nT:

| T2* | EMF | CRLB | Least-squares fit | FFT + interpolation | Zero-crossing fit |
|---|---|---|---|---|---|
| 0.5 s | 0.3 µV | 0.256 | 0.278 | 0.397 | fails (too few usable crossings) |
| 0.5 s | 0.5 µV | 0.153 | 0.137 | 0.206 | 0.640 |
| 0.5 s | 1.0 µV | 0.077 | 0.070 | 0.113 | 0.109 |
| 0.5 s | 1.65 µV | 0.046 | 0.049 | 0.075 | 0.076 |
| 1 s | 0.3 µV | 0.153 | 0.169 | 0.242 | **238** (cycle slips) |
| 1 s | 0.5 µV | 0.092 | 0.095 | 0.128 | 0.202 |
| 1 s | 1.0 µV | 0.046 | 0.039 | 0.063 | 0.046 |
| 1 s | 1.65 µV | 0.028 | 0.030 | 0.045 | 0.032 |
| 3 s | 0.3 µV | 0.108 | 0.092 | 0.169 | **45** (cycle slips) |
| 3 s | 0.5 µV | 0.065 | 0.073 | 0.115 | 0.075 |
| 3 s | 1.0 µV | 0.032 | 0.031 | 0.043 | 0.032 |
| 3 s | 1.65 µV | 0.020 | 0.024 | 0.035 | 0.025 |

(With 60 trials the rms values carry about ±10 % statistical uncertainty, which is why the fit is sometimes slightly below the CRLB.)

- **Fit bias:** within ±1.5 mHz (under 0.035 nT) in every case.
- **Minimum EMF for 1 nT (CRLB):** 0.077 µV (T2* 0.5 s), 0.046 µV (1 s), 0.033 µV (3 s). For 0.1 nT: 0.77 / 0.46 / 0.33 µV.
- **Quantization noise:** 14.5 µV rms at 16 bits, negligible against 2.12 mV/√Hz of analog noise.
- **Band-pass frequency pull:** the real Chebyshev response applied to a decaying sinusoid shifts the fitted frequency by **−2.4×10⁻⁶ mHz**, i.e. none.

**Field error caused by the clock** (x ppm of clock error is x ppm of field, i.e. 0.05 nT per ppm at 50 µT):

| Clock | Field error |
|---|---|
| HSI16 internal RC (±1 %) | **500 nT** |
| Crystal ±20 ppm | **1.0 nT** |
| Crystal ±10 ppm | 0.5 nT |
| TCXO ±2.5 ppm | 0.125 nT |
| TCXO ±0.5 ppm | 0.025 nT |

## What it proves
1. **Noise is not what limits a 1 nT measurement.** At the nominal 4.6 µV EMF and even at the worst-case 1 µV, the statistical error is 0.02–0.08 nT. The requirement is met with 10–30 times margin, down to about 0.05–0.08 µV of signal.
2. **The least-squares fit reaches the CRLB,** so it is the right Path B estimator. FFT interpolation is about 1.5 times worse. Zero-crossing counting matches the fit at good SNR but breaks down (cycle slips) below about 0.5 µV with T2* of 1 s or more.
3. **The clock sets the absolute accuracy.** An uncalibrated ±20 ppm crystal alone is a 1 nT error. **Use a ±0.5–2.5 ppm TCXO for the HSE (a previous team used ±0.5 ppm), or calibrate against a GPS 1 PPS.** Never time the record from HSI16.
4. **The analog filter does not bias the frequency.**

## What it does NOT prove
It says nothing about the error sources that will actually dominate:
- **Field gradients** (which set T2*: the principles reference allows only 2.5–15 nT of non-uniformity).
- **Mains and interference lines** inside the band.
- **Temperature drift of the clock.**
- **Heading error and magnetization of the platform.**

It also does not show that the real noise is Gaussian at 2.12 nV/√Hz. That needs a bench measurement with the coil connected.

## Known limitations
- Single-tone model: no mains harmonics, and no multi-exponential or beating FID (from field gradients across the two counter-wound halves).
- Idealised filter shape for the noise.
- 60 trials per point.
