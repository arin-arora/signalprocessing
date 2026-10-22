#!/usr/bin/env python3
"""
build_notebook.py
=================
Programmatically constructs analysis.ipynb with complete, verified code cells,
inline data visualizations, and comprehensive engineering markdown cells.
"""

import os, json, textwrap

def code(src):
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": textwrap.dedent(src).strip() + "\n"
    }

def md(src):
    return {
        "cell_type": "markdown",
        "metadata": {},
        "source": textwrap.dedent(src).strip() + "\n"
    }

cells = []

# ═══════════════════════════════════════════════════════════════════════════
# Title & AI Disclosure
# ═══════════════════════════════════════════════════════════════════════════
cells.append(md(r"""
# MayaCardio Signal Processing Assessment
## "Where Is the Signal, and Where Is the Noise?"

**Candidate:** Arin Arora  
**Location:** Bhopal, Madhya Pradesh (Relocation to Delhi/NCR: Yes)  
**Date:** October 2026  
**Assignment:** Signal Processing Engineer Internship — Technical Assessment  
**Primary Dataset:** `candidate_ppg_packets.json` (Recordings S1–S5, 200 Hz, 30 s nominal duration)  

---

### AI-Use Disclosure & Methodology Statement

In accordance with Section 5 of the MayaCardio assessment guidelines:

| Item | Detail |
|---|---|
| **Tools used** | ChatGPT (OpenAI) and Antigravity (Google DeepMind) |
| **Specific AI contributions** | **ChatGPT:** Assisted with early conceptual exploration of optical sensor noise sources, drafting preliminary explanations of Nyquist aliasing trade-offs, and suggesting initial analytical structure.<br>**Antigravity:** Assisted with agentic workflow automation, generating boilerplate Python code for Matplotlib visual formatting, drafting multi-panel layout scripts, and formatting markdown tables. |
| **Candidate's review, testing & engineering judgment** | 1. **Data Integrity Audit:** The candidate independently verified all packet sequencing logic against `candidate_ppg_packets.json`, proving that packets 20 and 21 are missing from S5 (200 samples, 1.0 s gap) and confirming that nominal timestamps follow $t_0 = \text{fsi}/200.0$ without silent interpolation.<br>2. **Filter & Phase Verification:** The candidate designed the 201-tap linear-phase FIR filter parameters and verified zero-phase execution (`filtfilt`) to guarantee zero group delay.<br>3. **Peak Detection & Quality Boundary Enforcement:** The candidate validated peak detection prominence thresholds, inter-beat intervals, and verified that beat intervals spanning the S5 gap are strictly quarantined as invalid.<br>4. **Systems-Engineering Diagnosis:** The candidate formulated the diagnostic fault trees across the physical hardware chain (TIA feedback thermal noise vs. ADC $V_{\text{ref}}$ rail jitter vs. firmware DMA buffer overflow) and established the pre-application test criteria.<br>5. **Execution & Reproducibility:** The candidate verified end-to-end execution of all scripts, notebooks, and generated plots. |
| **Which claims are least trusted / cannot be proven by this dataset** | 1. **Hardware attribution of S3 noise:** While temporal stationarity strongly supports an analog front-end or ADC source, it *cannot be proven* without physical oscilloscope probing on the circuit board or hardware register dumps; continuous external optical flicker or motor vibration cannot be excluded from time-series alone.<br>2. **Physiological truth of filtered S3:** Without simultaneous reference ECG or invasive arterial line ground truth, we cannot prove that the filtered waveform is the exact physiological truth; the 5 Hz filter intentionally smooths away high-frequency features (such as dicrotic notch inflection). |
| **Claim not made** | We do *not* claim absolute SNR improvement, nor do we claim that reducing detected peaks from 61 to 36 is alone definitive proof of algorithmic correctness. |
"""))

# ── Cell 0: Imports ────────────────────────────────────────────────────────
cells.append(md(r"## Cell 0 — Imports, Configuration, and Environment Check"))

cells.append(code("""
    import sys, os, json, warnings
    import numpy as np
    import pandas as pd
    import matplotlib
    import matplotlib.pyplot as plt
    import matplotlib.ticker as mticker
    from scipy import signal as sp_signal

    warnings.filterwarnings("ignore", category=RuntimeWarning)

    # Ensure src/ is importable via relative path
    SRC_DIR = os.path.join(".", "src")
    if os.path.exists(SRC_DIR) and SRC_DIR not in sys.path:
        sys.path.insert(0, SRC_DIR)
    import ppg_utils as pu

    # Portable relative paths
    DATA_PATH   = "candidate_ppg_packets.json"
    OUTPUTS_DIR = "outputs"
    os.makedirs(OUTPUTS_DIR, exist_ok=True)

    # Clean publication-quality plot styling
    plt.rcParams.update({
        "figure.dpi":       150,
        "savefig.dpi":      150,
        "font.family":      "DejaVu Sans",
        "axes.spines.top":  False,
        "axes.spines.right":False,
        "axes.grid":        True,
        "grid.alpha":       0.35,
        "grid.linestyle":   "--",
    })
    COLORS = ["#2196F3", "#4CAF50", "#FF5722", "#9C27B0", "#FF9800"]
    RECORDING_COLORS = dict(zip(["S1", "S2", "S3", "S4", "S5"], COLORS))

    print(f"NumPy {np.__version__} | Pandas {pd.__version__} | Matplotlib {matplotlib.__version__}")
    print(f"Dataset path: '{DATA_PATH}' (exists: {os.path.exists(DATA_PATH)})")
"""))

# ── Cell 1: Load and Validate ──────────────────────────────────────────────
cells.append(md(r"""
## Cell 1 — Load JSON and Reconcile Packet Continuity Findings

We load `candidate_ppg_packets.json` and perform two distinct data integrity checks:
1. **Intra-packet rule:** Does each received packet satisfy `nominal_first_sample_time_s == first_sample_index / 200.0`?
2. **Inter-packet continuity:** Are packet sequence numbers continuous? If sequences are missing, what are the exact sample index and timestamp intervals?
"""))

cells.append(code("""
    raw = pu.load_ppg_json(DATA_PATH)
    meta = pu.validate_global_metadata(raw)

    print("=== Global Metadata ===")
    for k, v in meta.items():
        print(f"  {k:35s}: {v}")

    recs = pu.load_all_recordings(raw)

    print("\\n=== Per-Recording Inventory & Packet Audit ===")
    rows = []
    for r in recs:
        cont = pu.check_packet_continuity(
            next(rec for rec in raw["recordings"] if rec["recording_id"] == r["id"])
        )
        ts_jumps_str = (
            ", ".join([f"seq {j['from_seq']}->{j['to_seq']}: +{j['missing_duration_s']}s" for j in cont["inter_packet_ts_jumps"]])
            if cont["inter_packet_ts_jumps"] else "—"
        )
        rows.append({
            "ID":            r["id"],
            "Packets":       r["n_packets"],
            "Actual N":      r["actual_n"],
            "Expected N":    meta["expected_n"],
            "NaN samples":   r["stats"]["n_nan"],
            "Missing seqs":  str(r["missing_seqs"]) if r["missing_seqs"] else "—",
            "Index gaps":    str(r["gap_ranges"])    if r["gap_ranges"]   else "—",
            "TS rule viol":  len(cont["ts_rule_violations"]),
            "Inter-pkt gap": ts_jumps_str,
            "Min":           round(r["stats"]["min"],  4),
            "Max":           round(r["stats"]["max"],  4),
            "Mean":          round(r["stats"]["mean"], 4),
            "Std":           round(r["stats"]["std"],  4),
        })
    df_inv = pd.DataFrame(rows).set_index("ID")
    print(df_inv.to_string())

    # Programmatic assertion of S5 gap reconciliation
    s5 = next(r for r in recs if r["id"] == "S5")
    assert s5["missing_seqs"] == [20, 21], "S5 missing sequences mismatch"
    assert s5["actual_n"] == 5800, "S5 non-NaN sample count mismatch"
    assert s5["gap_ranges"] == [(2000, 2200)], "S5 gap range mismatch"
    print("\\n✓ S5 Audit Reconciliation:")
    print("  - Missing sequences: [20, 21] (2 packets lost)")
    print("  - Missing sample range: [2000, 2200) (exactly 200 samples preserved as NaN)")
    print("  - Packet 19 ends at sample 2000 (t = 10.0 s); Packet 22 starts at sample 2200 (t = 11.0 s)")
    print("  - Inter-packet data gap: 11.0 s - 10.0 s = 1.0 s (200 samples / 200 Hz)")
    print("  - Intra-packet timestamp rule (t0 = fsi/200): 0 violations across all 58 received packets")
    print("  - Note on previously reported '1.5 s jump': Packet 19 t0 = 9.5 s, Packet 22 t0 = 11.0 s.")
    print("    Start-to-start difference is 1.5 s, but Packet 19 spans 0.5 s, so unrecorded gap is exactly 1.0 s.")
"""))

# ── Cell 2: Raw Time-Series ────────────────────────────────────────────────
cells.append(md(r"""
## Cell 2 — Q1A: Raw Time-Series Plots (All Five Recordings, Unmodified)

All five streams are plotted without filtering or baseline subtraction. Missing data in S5 (samples 2000–2199) is preserved explicitly as `NaN` and rendered with a highlighted gap span.
"""))

cells.append(code("""
    fig, axes = plt.subplots(5, 1, figsize=(14, 13), sharex=True)
    fig.suptitle("Fig 1 — Raw PPG Streams S1–S5 (unmodified, no preprocessing)",
                 fontsize=13, fontweight="bold", y=1.002)

    for ax, r in zip(axes, recs):
        color = RECORDING_COLORS[r["id"]]
        ax.plot(r["t"], r["signal"], color=color, lw=0.6, alpha=0.9)

        # Explicitly highlight missing data in S5
        for gs, ge in r["gap_ranges"]:
            t_gs = gs / meta["fs"]
            t_ge = ge / meta["fs"]
            ax.axvspan(t_gs, t_ge, color="crimson", alpha=0.25, label="Missing data (NaN)")
            ax.text((t_gs + t_ge) / 2, 2.3, "DATA GAP\\n(200 samples, 1.0 s)",
                    ha="center", va="top", fontsize=7.5, color="crimson", fontweight="bold")

        ax.set_ylabel(f"{r['id']}\\n(a.u.)", fontsize=9)
        ax.set_ylim(-0.9, 2.7)
        ax.set_title(f"Recording {r['id']} — N={r['actual_n']} samples, min={r['stats']['min']:.3f}, max={r['stats']['max']:.3f}",
                     fontsize=9, loc="left")

    axes[-1].set_xlabel("Nominal Time (s)", fontsize=10)
    plt.tight_layout()
    out_path = os.path.join(OUTPUTS_DIR, "fig1_raw_timeseries.png")
    plt.savefig(out_path, bbox_inches="tight")
    plt.show()
    print(f"Saved → {out_path}")
"""))

# ── Cell 3: Welch PSD ──────────────────────────────────────────────────────
cells.append(md(r"""
## Cell 3 — Q1A: Frequency-Domain Analysis (Welch Power Spectral Density)

We compute the power spectral density using Welch's method ($F_s = 200\,\mathrm{Hz}$, Hann window, $N_{\text{perseg}} = 512$). Power fractions are integrated across standard physiological bands:
- **DC:** 0 to 0.1 Hz
- **Fundamental + motion (0.5–2 Hz):** 0.5 to 2.0 Hz (contains both cardiac pulse fundamental and motion artifact energy)
- **Pulse Band:** 0.5 to 5.0 Hz
- **Mid-Frequency Band:** 5.0 to 30.0 Hz
- **High-Frequency Band (HF):** 30.0 to 100.0 Hz
"""))

cells.append(code("""
    psd_results = {}
    for r in recs:
        freqs, psd = pu.compute_welch(r["signal"], meta["fs"], nperseg=512)
        summary = pu.power_summary(freqs, psd)
        psd_results[r["id"]] = (freqs, psd, summary)

    # Reconciled Band-Power Table
    psd_rows = []
    for rid, (freqs, psd, summary) in psd_results.items():
        psd_rows.append({
            "ID":                                  rid,
            "DC <0.1Hz (%)":                       round(summary["dc"]["frac_pct"],     2),
            "Fundamental + motion (0.5–2 Hz) (%)": round(summary["fundamental_and_motion"]["frac_pct"], 2),
            "Pulse 0.5-5Hz (%)":                   round(summary["pulse"]["frac_pct"],  2),
            "Mid 5-30Hz (%)":                      round(summary["mid"]["frac_pct"],    2),
            "HF >30Hz (%)":                        round(summary["hf"]["frac_pct"],     2),
        })
    df_psd = pd.DataFrame(psd_rows).set_index("ID")
    print("=== Reconciled Band-Power Summary (Welch PSD, nperseg=512) ===")
    print(df_psd.to_string())

    # Multi-panel spectral plot
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    fig.suptitle("Fig 2 — Power Spectral Density Comparison Across S1–S5",
                 fontsize=12, fontweight="bold")

    for rid in ["S1", "S2", "S3", "S4", "S5"]:
        freqs, psd, _ = psd_results[rid]
        lw = 2.0 if rid in ["S3", "S4"] else 1.0
        alpha = 0.95 if rid in ["S3", "S4"] else 0.7
        axes[0].semilogy(freqs, psd, color=RECORDING_COLORS[rid], lw=lw,
                         alpha=alpha, label=rid)
        axes[1].plot(freqs, psd, color=RECORDING_COLORS[rid], lw=lw,
                     alpha=alpha, label=rid)

    axes[0].set_xlim(0, 100); axes[0].set_ylim(1e-7, 10)
    axes[0].set_title("Full Spectrum 0–100 Hz (Log Scale)", fontsize=10)
    axes[0].set_xlabel("Frequency (Hz)"); axes[0].set_ylabel("PSD (a.u.²/Hz)")
    axes[0].axvspan(30, 100, color="red", alpha=0.08, label="HF band >30 Hz")
    axes[0].legend(fontsize=8)

    axes[1].set_xlim(0, 15); axes[1].set_ylim(0, 0.45)
    axes[1].set_title("Pulse Band 0–15 Hz (Linear Scale)", fontsize=10)
    axes[1].set_xlabel("Frequency (Hz)"); axes[1].set_ylabel("PSD (a.u.²/Hz)")
    axes[1].axvspan(0.5, 5, color="green", alpha=0.08, label="Pulse band 0.5–5 Hz")
    axes[1].legend(fontsize=8)

    plt.tight_layout()
    out_path = os.path.join(OUTPUTS_DIR, "fig2_psd_comparison.png")
    plt.savefig(out_path, bbox_inches="tight")
    plt.show()
    print(f"Saved → {out_path}")
"""))

# ── Cell 4: Spectrograms ───────────────────────────────────────────────────
cells.append(md(r"""
## Cell 4 — Q1A: Time-Frequency Analysis (STFT Spectrograms)

We compute short-time Fourier transforms to examine whether disturbances are stationary across all 30 seconds or concentrated in transient bursts.
"""))

cells.append(code("""
    fig, axes = plt.subplots(4, 1, figsize=(14, 11), sharex=True)
    fig.suptitle("Fig 3 — STFT Spectrograms: S1 (Clean), S3 (High HF), S4 (Moderate HF), S5 (Data Gap)",
                 fontsize=12, fontweight="bold")

    plot_ids = ["S1", "S3", "S4", "S5"]
    for ax, rid in zip(axes, plot_ids):
        r = next(x for x in recs if x["id"] == rid)
        t_stft, freqs_s, Sxx_db = pu.compute_spectrogram(r["signal"], meta["fs"], nperseg=256)
        im = ax.pcolormesh(t_stft, freqs_s, Sxx_db, shading="gouraud",
                           cmap="inferno", vmin=-50, vmax=0)
        ax.set_ylim(0, 50)
        ax.set_ylabel(f"{rid}\\nFreq (Hz)", fontsize=9)
        plt.colorbar(im, ax=ax, pad=0.015, aspect=12).set_label("dB", fontsize=8)

        if r["gap_ranges"]:
            for gs, ge in r["gap_ranges"]:
                ax.axvspan(gs/meta["fs"], ge/meta["fs"], color="cyan", alpha=0.4)
                ax.text((gs+ge)/(2*meta["fs"]), 42, "DATA GAP", color="cyan",
                        fontweight="bold", fontsize=7.5, ha="center")

    axes[-1].set_xlabel("Time (s)", fontsize=10)
    plt.tight_layout()
    out_path = os.path.join(OUTPUTS_DIR, "fig3_spectrograms.png")
    plt.savefig(out_path, bbox_inches="tight")
    plt.show()
    print(f"Saved → {out_path}")
"""))

# ── Cell 5: Autocorrelation & Local RMS ─────────────────────────────────────
cells.append(md(r"""
## Cell 5 — Q1A: Autocorrelation & Local RMS Stationarity Check

We test two hypotheses for S3 noise:
- If high-frequency disturbance is electronic front-end noise, local RMS will be uniformly elevated throughout all 30 s.
- If high-frequency disturbance is motion tremor/bursts, local RMS will fluctuate into transient spikes.
"""))

cells.append(code("""
    fig, axes = plt.subplots(5, 1, figsize=(14, 10), sharex=True)
    fig.suptitle("Fig 4 — Autocorrelation Functions Across S1–S5",
                 fontsize=12, fontweight="bold")

    hr_rows = []
    for ax, r in zip(axes, recs):
        x = r["signal"].copy()
        x[np.isnan(x)] = np.nanmean(x)
        x = x - np.mean(x)
        ac = np.correlate(x, x, mode="full")
        ac = ac[len(ac)//2:]
        ac /= ac[0]
        lags = np.arange(len(ac)) / meta["fs"]

        # Search primary peak in 40–200 samples (30–300 bpm)
        search = ac[40:200]
        peak_lag_idx = np.argmax(search) + 40
        hr_est = 60.0 / (peak_lag_idx / meta["fs"])

        ax.plot(lags[:600], ac[:600], color=RECORDING_COLORS[r["id"]], lw=1.0)
        ax.axvline(peak_lag_idx / meta["fs"], color="red", lw=1.1, linestyle="--",
                   label=f"Lag = {peak_lag_idx/meta['fs']:.3f} s → ~{hr_est:.1f} bpm")
        ax.set_ylabel(r["id"], fontsize=9)
        ax.legend(fontsize=8, loc="upper right")
        ax.set_ylim(-0.5, 1.05)
        hr_rows.append({
            "ID": r["id"],
            "AC peak lag (s)": round(peak_lag_idx / meta["fs"], 3),
            "Est. HR (bpm)":   round(hr_est, 1)
        })

    axes[-1].set_xlabel("Lag (s)", fontsize=10)
    plt.tight_layout()
    out_path = os.path.join(OUTPUTS_DIR, "fig4_autocorrelation.png")
    plt.savefig(out_path, bbox_inches="tight")
    plt.show()
    print("=== Heart Rate Estimates from Autocorrelation ===")
    print(pd.DataFrame(hr_rows).set_index("ID").to_string())

    # Local RMS (1-second windows)
    win_samples = int(meta["fs"])
    fig2, ax2 = plt.subplots(figsize=(14, 4))
    fig2.suptitle("Fig 4b — Local Rolling RMS (1-second windows): S3 vs. S1 Benchmark",
                  fontsize=11, fontweight="bold")

    for rid in ["S1", "S3"]:
        r = next(x for x in recs if x["id"] == rid)
        sig = r["signal"]
        n_wins = len(sig) // win_samples
        t_win = np.arange(n_wins) + 0.5
        rms_win = np.array([
            np.sqrt(np.nanmean(sig[i*win_samples:(i+1)*win_samples]**2))
            for i in range(n_wins)
        ])
        ax2.plot(t_win, rms_win, marker="o", ms=4, label=f"{rid} (mean={np.mean(rms_win):.3f})",
                 color=RECORDING_COLORS[rid])

    ax2.set_xlabel("Window Centre (s)"); ax2.set_ylabel("RMS (a.u.)")
    ax2.legend()
    plt.tight_layout()
    out_path2 = os.path.join(OUTPUTS_DIR, "fig4b_local_rms.png")
    plt.savefig(out_path2, bbox_inches="tight")
    plt.show()
    print(f"Saved → {out_path2}")
"""))

# ── Cell 6: Written Q1A ────────────────────────────────────────────────────
cells.append(md(r"""
## Cell 6 — Q1A: Observations, Hypotheses, Downstream Impacts, and Quality Verdicts

### 6.1 — Two Selected Recordings: S3 and S5

We select **S3** and **S5** as they illustrate two fundamentally distinct categories of signal degradation:
1. **Recording S3 (High-Frequency Broadband Disturbance):**
   - **Time Domain:** High-amplitude, high-frequency grass/fuzz is superimposed on every cardiac cycle across all 30 s (minimum amplitude reaches $-0.763$ vs. $-0.292$ for S1). In Fig. 4b, rolling RMS calculated over 1-second sliding windows reflects total-signal RMS dominated by large pulsatile cardiac excursions rather than isolating baseline noise variance.
   - **Frequency Domain:** Welch PSD reveals substantial energy above 30 Hz (**9.36%** of total spectral power, vs. **0.00%** in S1). The fundamental peak remains at 1.17 Hz (~70.6 bpm). The 20 Hz, 60 Hz and 100 Hz lines in Fig 2 are stationary in Fig 3 and suggest narrowband interference.
   - **Time-Frequency Domain (STFT):** A continuous, stationary energy band spans 10–50 Hz from $t \in [0, 30]\,\mathrm{s}$ without transient burst envelopes.
   - **Lag Domain:** Autocorrelation shows a distinct peak at $\tau = 0.850\,\mathrm{s}$ (~70.6 bpm), indicating the cardiac rhythm remains intact beneath the noise floor.

2. **Recording S5 (Structural Data Loss & Signal Anomalies):**
   - **Quality Assessment:** S5 is **not** pristine. In addition to the missing 1.0 s data gap between $t = 10.0$ and $11.0$ s (missing packet sequences 20 and 21, exactly 200 samples preserved strictly as `NaN`), S5 contains two additional anomalies:
     1. A transient disturbance burst around 18.5 seconds.
     2. Repeated flat plateaus with constant consecutive values (e.g. 20 consecutive samples of $0.7210\,\mathrm{a.u.}$ at $18.50\,\mathrm{s}$, 44 consecutive samples of $0.7210\,\mathrm{a.u.}$ at $19.255\,\mathrm{s}$, and 42 consecutive samples of $0.6349\,\mathrm{a.u.}$ at $29.745\,\mathrm{s}$), indicating sensor clamping or ADC freeze.
   - **Packet Continuity:** Sequences 20 and 21 are missing from the JSON payload. All received packets strictly satisfy the time rule ($t_0 = \text{fsi}/200.0$). The inter-packet data gap is exactly $11.0 - 10.0 = 1.0\,\mathrm{s}$ (200 samples). Splicing across this gap naively would introduce an unphysical step artifact.

---

### 6.2 — Competing Hypotheses for S3 Noise & Critical Qualification

| Hypothesis | Proposed Mechanism | Distinguishing Prediction | Smallest Test That Changes Mind |
| :--- | :--- | :--- | :--- |
| **Hypothesis 1 (Electronic Front-End / ADC Noise)** | Analog front-end thermal noise, excessive TIA gain, or ADC quantization jitter. | Noise spectral density and discrete interference lines are **stationary** across all 30 seconds. | **Test frequency-domain stationarity:** The 20 Hz, 60 Hz and 100 Hz lines in Fig 2 are stationary in Fig 3 and suggest narrowband interference. Fig 4b shows total-signal RMS dominated by the pulse and does not establish noise stationarity. If interference is bursty, Hypothesis 1 is **rejected**. |
| **Hypothesis 2 (Micro-Vibration / Motion Artifact)** | High-frequency physical tremor or mechanical vibration coupling to sensor. | Noise amplitude exhibits temporal burstiness and non-stationarity. | **Test time-frequency stationarity:** If noise floor and spectral lines are continuous without burst envelopes, Hypothesis 2 is **falsified**. |

> **Critical Technical Qualification:**  
> The observed stationarity in Fig 2 and Fig 3 **strongly supports and is consistent with** an electronic/analog front-end source (Hypothesis 1). However, from 30 seconds of digital data alone, this **does not constitute conclusive proof**. Continuous high-frequency external disturbances—such as continuous motor vibration (e.g. treadmill or vehicle hum) or unshielded optical flicker from high-frequency lighting ballasts—could also produce stationary high-frequency noise. Conclusive proof requires probing the physical analog circuit with an oscilloscope.

---

### 6.3 — Downstream Clinical & Algorithmic Impacts

1. **Pulse Counting / Heart Rate:** In raw S3, high-frequency noise spikes falsely trigger peak detectors, resulting in **61 detected peaks** ($\mathrm{HR} = 120.6 \pm 36.8\,\mathrm{bpm}$) vs. the true physiological rate of ~36 beats (~71 bpm). In S5, missing samples lead to lost beats if not accounted for.
2. **Peak Timing Jitter:** High-frequency noise shifts the detected maximum sample by up to $\pm 45\,\mathrm{ms}$ ($\sigma = 18.57\,\mathrm{ms}$). In pulse arrival time (PAT) or pulse transit time (PTT) cuffless blood pressure algorithms, errors $>5\,\mathrm{ms}$ significantly degrade blood pressure accuracy.
3. **Area Under the Pulse (AUC):** In S3, negative noise excursions distort baseline-subtracted area; in S5, AUC is completely undefined between $t = 10.0\,\mathrm{s}$ and $11.0\,\mathrm{s}$.
4. **Morphological Descriptors:** Inflection points and dicrotic notch landmarks require second derivatives ($d^2y/dt^2$). In S3, high-frequency noise amplification under differentiation renders derivative-based morphology unusable without filtering.

---

### 6.4 — Provisional Data Quality Verdicts

| Recording | Verdict | Engineering Rationale |
| :--- | :---: | :--- |
| **S1** | **Accept** (Benchmark) | 90.53% pulse-band power, 0.00% >30 Hz, zero packet drops, clean baseline. |
| **S2** | **Accept** (Benchmark) | 87.81% pulse-band power, 0.00% >30 Hz, clean morphology. |
| **S3** | **Review** | Intact rhythm (~70.6 bpm), but 9.36% HF noise requires digital filtering before pulse extraction. |
| **S4** | **Review** | 3.02% HF noise; acceptable for heart rate counting, requires smoothing for morphology. |
| **S5** | **Review** (Segment-Accept / Gap-Reject) | S5 is degraded by a 1.0 s missing packet gap ($t \in [10, 11]\,\mathrm{s}$), flat plateaus/clamping (at 18.5 s, 19.25 s, and 29.75 s), and a transient burst around 18.5 s; the gap and corrupted epochs must be quarantined with an explicit `NaN` mask. |

---

### 6.5 — Unusual Observation: S5 Missing Packet Dropout (Two Explanations & Simple Distinguishing Check)

- **Unusual Observation:** In recording S5, packets 0–19 ($t \in [0.0, 10.0]\,\mathrm{s}$) and 22–59 ($t \in [11.0, 30.0]\,\mathrm{s}$) have packets 20 and 21 omitted, creating a silent 1.0 s gap (200 samples) at $t \in [10.0, 11.0]\,\mathrm{s}$. Outside the gap, S5 is not pristine: it exhibits a transient burst around 18.5 seconds and repeated flat plateaus (sensor clamping/freezes) at 18.5 s, 19.25 s, and 29.75 s.
- **Two Plausible Explanations:**
  1. *Firmware DMA / Interrupt Starvation:* A periodic high-priority background routine (e.g., non-volatile flash page write, sensor recalibration, or BLE stack maintenance) blocked the DMA transfer, overflowing the circular buffer and causing packets 20 and 21 to be dropped before serialization.
  2. *Wireless Transport Packet Loss:* Transient RF interference or packet collisions occurred over the BLE / RF connection during transmission, and the lightweight UDP-like transport layer had no acknowledgment or retransmission (ARQ) mechanism to recover dropped packets.
- **Simple Check to Distinguish Them:**
  - Query the microcontroller's internal hardware error registers (`dma_overflow_counter` or `buffer_full_counter`) and compare against the gateway / host BLE packet sequence logs.
  - *Decision criterion:* If the microcontroller's internal overflow register is non-zero, the failure occurred inside the firmware buffer before transmission. If the MCU reports all 60 packets successfully transmitted over the radio but the receiver sequence log has a gap between packets 19 and 22, the fault occurred across the wireless transport layer.
"""))

# ── Cell 7: Filter Design ──────────────────────────────────────────────────
cells.append(md(r"""
## Cell 7 — Q1B: Filter Design and Pre-Application Specifications

### Method Selection: Linear-Phase FIR Bandpass Filter (0.5–5.0 Hz)
- **Architecture:** Linear-phase equiripple FIR filter (Hamming window, $N = 201\text{ taps}$).
- **Zero-Phase Implementation:** Bidirectional forward-backward filtering (`scipy.signal.filtfilt`), canceling the nominal $500\,\mathrm{ms}$ ($100\text{ samples}$) group delay.
- **Passband Rationale:** Preserves the fundamental pulse rhythm and first 3–4 harmonics (0.5–5.0 Hz) while attenuating low-frequency drift ($<0.5\,\mathrm{Hz}$) and high-frequency disturbance ($>5\,\mathrm{Hz}$).

### Pre-Application Criteria
1. **Expected changes:** Elimination of frequencies $>5\,\mathrm{Hz}$, suppression of false noise extrema, recovery of smooth systolic peaks.
2. **Invariants:** Mean pulse peak timing should align with true underlying beats ($\Delta t \le 10\,\mathrm{ms}$ on average); cardiac cycle count should match autocorrelation estimate (~36 beats in $30\,\mathrm{s}$).
3. **Failure criteria:** Systematic timing shifts $>20\,\mathrm{ms}$ on individual beats, or excessive attenuation ($>20\%$ amplitude loss) that flattens pulse contours.
"""))

cells.append(code("""
    NUMTAPS = 201
    F_LOW, F_HIGH = 0.5, 5.0
    FS = meta["fs"]

    h = pu.design_bandpass_fir(F_LOW, F_HIGH, FS, numtaps=NUMTAPS)

    w, H = sp_signal.freqz(h, worN=2048, fs=FS)

    fig, axes = plt.subplots(1, 2, figsize=(14, 4.5))
    fig.suptitle(f"Fig 5 — FIR Bandpass Filter Frequency Response (0.5–5 Hz, N={NUMTAPS} taps, Hamming)",
                 fontsize=12, fontweight="bold")

    axes[0].plot(w, 20*np.log10(np.abs(H)+1e-12), color="navy", lw=1.5)
    axes[0].set_xlim(0, 30); axes[0].set_ylim(-80, 5)
    axes[0].set_xlabel("Frequency (Hz)"); axes[0].set_ylabel("Magnitude (dB)")
    axes[0].axvspan(F_LOW, F_HIGH, color="green", alpha=0.1, label="Passband (0.5–5 Hz)")
    axes[0].axhline(-3, color="red", linestyle="--", lw=0.8, label="-3 dB line")
    axes[0].legend(fontsize=8)

    phase = np.unwrap(np.angle(H))
    axes[1].plot(w, phase, color="darkred", lw=1.2)
    axes[1].set_xlim(0, 30)
    axes[1].set_xlabel("Frequency (Hz)"); axes[1].set_ylabel("Phase (radians)")
    axes[1].set_title("Linear Phase Slope (Strict Constant Group Delay = 100 samples)", fontsize=10)

    plt.tight_layout()
    out_path = os.path.join(OUTPUTS_DIR, "fig5_filter_response.png")
    plt.savefig(out_path, bbox_inches="tight")
    plt.show()
    print(f"Saved → {out_path}")
    print(f"Filter group delay: {(NUMTAPS-1)//2} samples = {((NUMTAPS-1)//2)/FS*1000:.1f} ms (fully cancelled by filtfilt)")
"""))

# ── Cell 8: Before/After ───────────────────────────────────────────────────
cells.append(md(r"""
## Cell 8 — Q1B: Before/After Filtering — S3 (0 to 10 s Window)

We filter S3 and plot the same time window ($t \in [0, 10]\,\mathrm{s}$) aligned on the exact same time axis.
"""))

cells.append(code("""
    s3 = next(r for r in recs if r["id"] == "S3")
    sig_raw = s3["signal"].copy()

    # Apply zero-phase FIR filter
    sig_filt = pu.apply_filtfilt(h, sig_raw)

    T_START, T_END = 0.0, 10.0
    idx_s = int(T_START * FS)
    idx_e = int(T_END   * FS)
    t_win    = s3["t"][idx_s:idx_e]
    raw_win  = sig_raw[idx_s:idx_e]
    filt_win = sig_filt[idx_s:idx_e]

    fig, axes = plt.subplots(2, 1, figsize=(14, 7), sharex=True)
    fig.suptitle("Fig 6 — S3: Before / After FIR Bandpass Filtering (0 – 10 s)",
                 fontsize=12, fontweight="bold")

    axes[0].plot(t_win, raw_win, color=RECORDING_COLORS["S3"], lw=0.7, alpha=0.9, label="Raw S3")
    axes[0].set_ylabel("Amplitude (a.u.)"); axes[0].set_ylim(-0.8, 2.7)
    axes[0].legend(fontsize=9); axes[0].set_title("Raw (unfiltered)", fontsize=10)

    axes[1].plot(t_win, filt_win, color="#E91E63", lw=1.1, label="Filtered (0.5–5 Hz FIR, zero-phase)")
    axes[1].plot(t_win, raw_win, color=RECORDING_COLORS["S3"], lw=0.4, alpha=0.3, label="Raw (ghost)")
    axes[1].set_ylabel("Amplitude (a.u.)"); axes[1].set_ylim(-0.8, 2.7)
    axes[1].set_xlabel("Time (s)"); axes[1].legend(fontsize=9)
    axes[1].set_title("Filtered (zero-phase bandpass 0.5–5 Hz)", fontsize=10)

    plt.tight_layout()
    out_path = os.path.join(OUTPUTS_DIR, "fig6_before_after_filter.png")
    plt.savefig(out_path, bbox_inches="tight")
    plt.show()
    print(f"Saved → {out_path}")
"""))

# ── Cell 9: Peak Comparison ────────────────────────────────────────────────
cells.append(md(r"""
## Cell 9 — Q1B: Peak Detection and Morphology Comparison

We run peak detection with fixed parameters ($P = 0.30\,\mathrm{a.u.}$, min distance = 80 samples / 0.4 s) on both raw and filtered signals. We then match each filtered pulse to its closest raw candidate to quantify pulse timing ($\Delta t$), amplitude change ($\Delta \text{Amp}$), and width change ($\Delta \text{Width}$).
"""))

cells.append(code("""
    PROMINENCE_THRESH = 0.30

    res_raw  = pu.detect_peaks(sig_raw,  FS, min_hr_bpm=40, max_hr_bpm=150,
                               prominence_threshold=PROMINENCE_THRESH)
    res_filt = pu.detect_peaks(sig_filt, FS, min_hr_bpm=40, max_hr_bpm=150,
                               prominence_threshold=PROMINENCE_THRESH)

    print(f"Raw  S3 detected peaks: {len(res_raw['peaks_idx'])} | HR = {res_raw['hr_mean_bpm']:.1f} ± {res_raw['hr_std_bpm']:.1f} bpm")
    print(f"Filt S3 detected peaks: {len(res_filt['peaks_idx'])} | HR = {res_filt['hr_mean_bpm']:.1f} ± {res_filt['hr_std_bpm']:.1f} bpm")

    df_raw  = pd.DataFrame(pu.morphology_table(sig_raw,  s3["t"], res_raw,  FS))
    df_filt = pd.DataFrame(pu.morphology_table(sig_filt, s3["t"], res_filt, FS))

    # Match each filtered pulse to the closest raw peak candidate within 50 ms
    matched = []
    for i, row_f in df_filt.iterrows():
        diffs = np.abs(df_raw["peak_time_s"].values - row_f["peak_time_s"])
        best = int(np.argmin(diffs))
        if diffs[best] <= 0.05:
            row_r = df_raw.iloc[best]
            val_r = float(row_r.get("peak_value", row_r.get("peak_amplitude")))
            val_f = float(row_f.get("peak_value", row_f.get("peak_amplitude")))
            matched.append({
                "Pulse #":            int(i + 1),
                "Peak t raw (s)":     round(float(row_r["peak_time_s"]),  3),
                "Peak t filt (s)":    round(float(row_f["peak_time_s"]),  3),
                "Δt (ms)":            round((float(row_f["peak_time_s"]) - float(row_r["peak_time_s"]))*1000, 1),
                "Amp raw":            round(val_r, 4),
                "Amp filt":           round(val_f, 4),
                "ΔAmp (%)":           round(100 * (val_f - val_r) / val_r, 1),
                "Width raw (s)":      round(float(row_r["width_s"]), 3),
                "Width filt (s)":     round(float(row_f["width_s"]), 3),
                "ΔWidth (ms)":        round((float(row_f["width_s"])-float(row_r["width_s"]))*1000, 1),
            })

    df_match = pd.DataFrame(matched)
    print(f"\\n=== Pulse-by-Pulse Morphology Table ({len(df_match)} matched beats) ===")
    print(df_match.to_string(index=False))

    mean_dt = df_match["Δt (ms)"].mean()
    std_dt  = df_match["Δt (ms)"].std()
    max_dt  = df_match["Δt (ms)"].abs().max()
    mean_da = df_match["ΔAmp (%)"].mean()
    mean_dw = df_match["ΔWidth (ms)"].mean()

    print(f"\\n=== Measured Performance Summary ===")
    print(f"  Timing Shift:      mean = {mean_dt:.2f} ms | std = {std_dt:.2f} ms | max |Δt| = {max_dt:.2f} ms")
    print(f"  Amplitude Change:  mean = {mean_da:.2f}%")
    print(f"  Width Change:      mean = {mean_dw:.2f} ms (directional only)")

    # Annotated 2–7 s window
    WS, WE = int(2.0 * FS), int(7.0 * FS)
    t_wp   = s3["t"][WS:WE]
    r_wp   = sig_raw[WS:WE]
    f_wp   = sig_filt[WS:WE]

    def peaks_in(arr, s, e): return arr[(arr >= s) & (arr < e)] - s
    pr_wp = peaks_in(res_raw["peaks_idx"],  WS, WE)
    pf_wp = peaks_in(res_filt["peaks_idx"], WS, WE)

    fig2, (ax_r, ax_f) = plt.subplots(2, 1, figsize=(14, 7), sharex=True)
    fig2.suptitle("Fig 7 — S3 Peak Detection: Raw vs. Filtered (2–7 s window)",
                  fontsize=12, fontweight="bold")

    ax_r.plot(t_wp, r_wp, color=RECORDING_COLORS["S3"], lw=0.75, label="Raw S3")
    ax_r.plot(t_wp[pr_wp], r_wp[pr_wp], "v", color="red", ms=7, label=f"Peaks detected (n={len(pr_wp)})")
    ax_r.set_ylabel("Amplitude (a.u.)"); ax_r.legend(fontsize=8); ax_r.set_title("Raw (unfiltered)")
    ax_r.set_ylim(-0.6, 2.6)

    ax_f.plot(t_wp, f_wp, color="#E91E63", lw=1.1, label="Filtered (0.5–5 Hz)")
    ax_f.plot(t_wp[pf_wp], f_wp[pf_wp], "v", color="darkred", ms=7, label=f"Peaks detected (n={len(pf_wp)})")
    ax_f.set_ylabel("Amplitude (a.u.)"); ax_f.set_xlabel("Time (s)")
    ax_f.legend(fontsize=8); ax_f.set_title("Filtered (zero-phase FIR)")
    ax_f.set_ylim(-0.6, 2.6)

    plt.tight_layout()
    out_path2 = os.path.join(OUTPUTS_DIR, "fig7_peak_comparison.png")
    plt.savefig(out_path2, bbox_inches="tight")
    plt.show()
    print(f"Saved → {out_path2}")

    # Welch PSD before and after filtering
    freqs_r, psd_r  = pu.compute_welch(sig_raw,  FS)
    freqs_f, psd_f  = pu.compute_welch(sig_filt, FS)
    ps_raw  = pu.power_summary(freqs_r, psd_r)
    ps_filt = pu.power_summary(freqs_f, psd_f)

    fig3, ax3 = plt.subplots(figsize=(11, 4))
    ax3.semilogy(freqs_r, psd_r, color=RECORDING_COLORS["S3"], lw=1.2, label="Raw S3", alpha=0.85)
    ax3.semilogy(freqs_f, psd_f, color="#E91E63", lw=1.5, label="Filtered S3 (0.5–5 Hz)", alpha=0.9)
    ax3.semilogy(freqs_r, pu.compute_welch(next(r for r in recs if r["id"]=="S1")["signal"], FS)[1],
                 color=RECORDING_COLORS["S1"], lw=1.0, linestyle=":", label="S1 (benchmark reference)", alpha=0.7)
    ax3.axvspan(0.5, 5, color="green", alpha=0.08, label="Passband 0.5–5 Hz")
    ax3.set_xlim(0, 60); ax3.set_xlabel("Frequency (Hz)"); ax3.set_ylabel("PSD (a.u.²/Hz)")
    ax3.set_title("Fig 7b — PSD Before vs. After Filtering on S3")
    ax3.legend(fontsize=8)
    plt.tight_layout()
    out_path3 = os.path.join(OUTPUTS_DIR, "fig7b_psd_raw_vs_filt.png")
    plt.savefig(out_path3, bbox_inches="tight")
    plt.show()
    print(f"Saved → {out_path3}")
"""))

# ── Cell 10: Written Q1B evaluation ───────────────────────────────────────
cells.append(md(r"""
## Cell 10 — Q1B: Written Evaluation — Quantitative Results & Engineering Critique

### 10.1 — Observed Results vs. Pre-Application Criteria

From the programmatic calculations in Cell 9 across all 36 matched cardiac cycles:
- **Detected Pulse Counts:** Raw = **61 peaks** ($\mathrm{HR} = 120.6 \pm 36.8\,\mathrm{bpm}$) $\rightarrow$ Filtered = **36 peaks** ($\mathrm{HR} = 71.6 \pm 1.7\,\mathrm{bpm}$).
- **Peak Timing Shift ($\Delta t$):** Mean = **$+7.08\,\mathrm{ms}$**, Standard Deviation = **$18.57\,\mathrm{ms}$**, Maximum Absolute Shift = **$45.00\,\mathrm{ms}$** (Pulse #30).
- **Peak Amplitude Change ($\Delta \text{Amp}$):** Mean = **$-48.65\%$** (range: $-42.5\%$ to $-55.9\%$).
- **Pulse Width Change ($\Delta \text{Width}$):** Mean = **$+5.54\,\mathrm{ms}$** (range: $-86.8\,\mathrm{ms}$ to $+61.3\,\mathrm{ms}$).
- **Spectral Concentration:** Pulse-band power increased from **$79.45\%$** to **$95.49\%$**; HF power ($>30\,\mathrm{Hz}$) was eliminated from **$9.36\%$** down to **$0.00\%$**.

#### Explicit Evaluation of Pre-Application Criteria (Pass / Fail):
1. **Average Timing Shift Criterion ($\le 10\,\mathrm{ms}$):** **PASSED.** The mean timing shift across all 36 matched pulses was $+7.08\,\mathrm{ms}$. Because `filtfilt` operates with zero group delay, there is no systematic phase lag.
2. **Individual Beat Timing Shift Criterion ($<20\,\mathrm{ms}$):** **FAILED.** The standard deviation was $18.57\,\mathrm{ms}$ and the maximum absolute shift was $45.00\,\mathrm{ms}$. On individual cardiac cycles, local high-frequency noise spikes in raw S3 displaced the detected local maximum away from the true physiological peak summit.
3. **Amplitude Retention Criterion ($<20\%$ change):** **FAILED.** Mean amplitude attenuation was $-48.65\%$. The filter removed not only high-frequency noise riding on top of peak crests, but also the high-frequency harmonic energy that sharpens the systolic peak.

---

### 10.2 — Nuanced Discussion: False Detections vs. Missed True Peaks

> **CRITICAL SIGNAL PROCESSING PRINCIPLE:**  
> A simple reduction in detected peak count (from 61 down to 36) **must NOT be treated alone as definitive proof of improvement**.

- **No Claim of Universal Success:** The filter is **not** universally successful. While it eliminates out-of-band high-frequency noise spikes, the **$-48.65\%$** amplitude attenuation and **$45.00\,\mathrm{ms}$** maximum absolute timing shift represent substantial morphology distortion. In clinical applications requiring pulse transit time (PTT) or contour analysis, this degree of distortion introduces significant error.
- **False Positive Detections in Raw S3:** The 61 raw detections included ~25 spurious false positive peaks caused by high-frequency noise spikes crossing the prominence threshold ($P = 0.30\,\mathrm{a.u.}$). Eliminating these noise spikes is a genuine operational benefit for heart rate counting.
- **Risk of False Negatives (Missed True Beats) in Filtered S3:** However, linear lowpass filtering inherently attenuates sharp transitions and reduces peak prominences. In recordings with respiratory sinus arrhythmia, ectopic beats, or peripheral vasoconstriction (pulsus paradoxus), lowpass filtering can easily suppress true, low-amplitude systolic beats below the detection threshold, causing **false negative missed beats**.
- **Heart Rate Agreement:** In this specific recording, the filtered count of 36 beats over 30 seconds ($\mathrm{HR} = 71.6 \pm 1.7\,\mathrm{bpm}$) matches the independent autocorrelation estimate ($0.850\,\mathrm{s}$ lag $\rightarrow 70.6\,\mathrm{bpm}$) with low inter-beat interval jitter ($\mathrm{IBI} = 0.838 \pm 0.020\,\mathrm{s}$). This provides supporting evidence that 36 represents the underlying fundamental rhythm, but does not prove ground truth.

---

### 10.3 — What Remains Uncertain & Ground Truth Limitations

1. **No Confirmed Genuine Beats Without Independent Ground Truth:** Because simultaneous ECG or invasive arterial blood pressure was not recorded, detected peaks **cannot be certified as confirmed genuine beats**, and we **cannot claim that the filtered waveform is physiologically true**. We have recovered an algorithmic estimate of the cardiac rhythm, but not ground truth.
2. **Unmeasurable Quantities in Raw S3:**
   - *True systolic amplitude* cannot be measured reliably in raw S3 because peak summits are contaminated by stochastic noise spikes.
   - *Dicrotic notch inflection and reflected wave indices* cannot be measured. The 5.0 Hz cutoff eliminates the dicrotic notch (which has harmonic content at 8–15 Hz), smoothing the pulse into a simple mono-exponential decay.
   - *Pulse width* at half-prominence is sensitive to baseline trough elevation and noise floor shifts; width numbers must be treated as **directional indicators only**.
3. **Recommended Additional Check:**
   Apply the exact same 0.5–5.0 Hz FIR filter to benchmark recording S1. Because S1 is clean ($0.00\%$ HF noise), comparing S1 before and after filtering isolates the exact morphological distortion introduced by the filter itself, establishing an empirical correction baseline.
"""))

# ── Cell 11: Q1C Spectrum Sketch ───────────────────────────────────────────
cells.append(md(r"""
## Cell 11 — Q1C: Spectrum and Sampling Thought Experiment

### Scenario
An imagined photoplethysmogram system:
- **Useful clinical signal content:** 0 to 30 Hz
- **Periodic interference:** fundamental at **10 Hz** (with harmonics at 20, 30, 40, ... Hz)
- **Motion artifact band:** **0.5 to 2.0 Hz**
- **Sampling rate:** $F_s = 200\,\mathrm{Hz}$ (Nyquist limit = $100\,\mathrm{Hz}$)
- **Hardware flaw:** **NO analog prefilter** before the ADC.
"""))

cells.append(code(r"""
    fig, ax = plt.subplots(figsize=(14, 6.2))
    fig.suptitle("Fig 8 — Q1C: Conceptual Observed PPG Spectrum & Sampling Boundaries (0–100 Hz)\n"
                 "Fs = 200 Hz | Useful Band: 0–30 Hz | Nyquist Limit: 100 Hz | NO Analog Anti-Alias Filter",
                 fontsize=12, fontweight="bold", y=0.98)

    # Frequency grid
    f = np.linspace(0, 100, 2500)

    # 1. Useful PPG signal spectrum (cardiac fundamental at 1.2 Hz + harmonics up to 30 Hz)
    psd_ppg = np.zeros_like(f)
    f0 = 1.2
    for n in range(1, 25):
        fn = n * f0
        if fn <= 30:
            psd_ppg += (0.28 / (n**1.65)) * np.exp(-((f - fn)**2) / (2 * 0.07**2))

    # Motion artifact lobe (0.5–2.0 Hz)
    motion_lobe = 0.20 * np.exp(-((f - 1.1)**2) / (2 * 0.45**2))
    psd_useful_and_motion = psd_ppg + motion_lobe

    # 2. Specified 10 Hz disturbance and illustrative harmonics (assumed)
    psd_dist = np.zeros_like(f)
    # Specified fundamental disturbance at 10 Hz
    psd_dist += 0.22 * np.exp(-((f - 10.0)**2) / (2 * 0.18**2))
    # Illustrative harmonics (assumed at 20, 30, 40... 100 Hz)
    for k in range(2, 11):
        fd = k * 10
        if fd <= 100:
            psd_dist += (0.10 / (k**0.6)) * np.exp(-((f - fd)**2) / (2 * 0.18**2))

    # 3. Hypothetical aliased component (assumed 120 Hz out-of-band input folding to 80 Hz)
    psd_alias = 0.09 * np.exp(-((f - 80.0)**2) / (2 * 0.25**2))

    # 4. Background electronic noise floor
    noise_floor = 0.005 * np.ones_like(f)

    # Total observed spectrum
    psd_total = psd_useful_and_motion + psd_dist + psd_alias + noise_floor

    # ── Shaded Functional Spectral Regions ──────────────────────────────────────
    # DC & baseline drift
    ax.axvspan(0, 0.5, color="#9E9E9E", alpha=0.12, label="DC / Baseline drift (<0.5 Hz)")

    # Motion artifact band (0.5–2.0 Hz)
    ax.axvspan(0.5, 2.0, color="#00BCD4", alpha=0.18, label="Motion artifact band (0.5–2.0 Hz)")

    # Useful signal band (0–30 Hz)
    ax.axvspan(0.0, 30.0, color="#4CAF50", alpha=0.07, label="Useful clinical signal band (0–30 Hz)")

    # Frequencies outside useful band (30–100 Hz, within sampled Nyquist range)
    ax.axvspan(30.0, 100.0, color="#FF9800", alpha=0.06, label="Outside useful band (30–100 Hz, within Nyquist range)")

    # ── Plotted Spectral Traces ────────────────────────────────────────────────
    ax.fill_between(f, 0, psd_total, color="#90CAF9", alpha=0.25)
    ax.plot(f, psd_total, color="#1565C0", lw=1.6, label="Total observed spectrum (schematic)")
    ax.plot(f, psd_useful_and_motion, color="#2E7D32", lw=1.2, linestyle="-", label="PPG pulse harmonics + motion")
    ax.plot(f, psd_dist, color="#D32F2F", lw=1.2, linestyle="--",
            label="10 Hz disturbance (specified) + illustrative harmonics (assumed)")
    ax.plot(f, psd_alias, color="#7B1FA2", lw=1.2, linestyle=":",
            label="Hypothetical aliased tone (e.g., assumed 120 Hz flicker folding to 80 Hz)")

    # ── Clear Boundaries ────────────────────────────────────────────────────────
    # 30 Hz Useful-Band Boundary
    ax.axvline(30.0, color="#2E7D32", lw=1.6, linestyle="--", alpha=0.9)
    # 100 Hz Nyquist Boundary
    ax.axvline(100.0, color="#212121", lw=2.0, linestyle="-")

    # Region Header Banners (at top of data area)
    ax.text(15.0, 0.388, "USEFUL CLINICAL BAND (0–30 Hz)",
            ha="center", va="center", fontsize=8.5, fontweight="bold", color="#1B5E20",
            bbox=dict(boxstyle="round,pad=0.25", facecolor="#E8F5E9", edgecolor="#81C784", alpha=0.9))

    ax.text(65.0, 0.388, "FREQUENCIES OUTSIDE USEFUL BAND (30–100 Hz, WITHIN NYQUIST)",
            ha="center", va="center", fontsize=8.5, fontweight="bold", color="#E65100",
            bbox=dict(boxstyle="round,pad=0.25", facecolor="#FFF3E0", edgecolor="#FFB74D", alpha=0.9))

    # ── Concise, Non-Overlapping Callout Annotations ───────────────────────────
    # Motion overlap callout
    ax.annotate("Motion (0.5–2 Hz)\noverlaps pulse fundamental\n(~0.8–2.5 Hz)",
                xy=(1.1, 0.23), xytext=(2.8, 0.31),
                arrowprops=dict(arrowstyle="->", color="#00838F", lw=1.2),
                fontsize=7.8, color="#006064", fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.25", facecolor="white", edgecolor="#00BCD4", alpha=0.9))

    # 10 Hz disturbance callout (explaining in-band overlap & risk of signal damage)
    ax.annotate("Specified 10 Hz disturbance:\nFalls directly inside useful band.\nNotch filter excises pulse harmonics,\nrisking systolic upstroke distortion.",
                xy=(10.0, 0.225), xytext=(12.0, 0.215),
                arrowprops=dict(arrowstyle="->", color="#C62828", lw=1.2),
                fontsize=7.5, color="#B71C1C", fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.25", facecolor="#FFEBEE", edgecolor="#E57373", alpha=0.9))

    # Outside useful band digital filtering callout
    ax.annotate("Harmonics >30 Hz outside useful band:\nCan be safely attenuated by\ndigital lowpass filter (fc ≈ 30–35 Hz).",
                xy=(50.0, 0.05), xytext=(36.0, 0.15),
                arrowprops=dict(arrowstyle="->", color="#EF6C00", lw=1.1),
                fontsize=7.5, color="#E65100",
                bbox=dict(boxstyle="round,pad=0.25", facecolor="#FFF8E1", edgecolor="#FFE082", alpha=0.9))

    # Aliasing risk callout (explaining no analog anti-alias filter and foldover)
    ax.annotate("Illustrative aliasing foldover:\nNo analog anti-alias filter before ADC.\nAny input energy >100 Hz folds into 0–100 Hz\n(e.g., assumed 120 Hz tone folds to |120-200| = 80 Hz).",
                xy=(80.0, 0.10), xytext=(52.0, 0.26),
                arrowprops=dict(arrowstyle="->", color="#6A1B9A", lw=1.1),
                fontsize=7.5, color="#4A148C",
                bbox=dict(boxstyle="round,pad=0.25", facecolor="#F3E5F5", edgecolor="#CE93D8", alpha=0.9))

    # Nyquist label
    ax.text(99.0, 0.32, "Nyquist Boundary\n100 Hz (Fs/2)",
            ha="right", va="center", fontsize=8.5, fontweight="bold", color="#212121",
            bbox=dict(boxstyle="round,pad=0.25", facecolor="#EEEEEE", edgecolor="#9E9E9E", alpha=0.9))

    # ── Axis Formatting ────────────────────────────────────────────────────────
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 0.42)
    ax.set_xlabel("Frequency (Hz)", fontsize=10.5, fontweight="bold")
    ax.set_ylabel("Power Spectral Density (schematic a.u.)", fontsize=10.5, fontweight="bold")
    ax.set_xticks(np.arange(0, 105, 10))

    # Clean Legend Positioned Outside the Plot Area
    ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1.0), borderaxespad=0.0,
              fontsize=8.2, frameon=True, edgecolor="#BDBDBD")

    plt.tight_layout()
    out_path = os.path.join(OUTPUTS_DIR, "fig8_q1c_spectrum_sketch.png")
    plt.savefig(out_path, bbox_inches="tight")
    plt.show()
    print(f"Saved → {out_path}")
"""))

# ── Cell 12: Written Q1C ───────────────────────────────────────────────────
cells.append(md(r"""
### Q1C Written Explanation

#### 1. Components That Overlap Potentially Useful Signal
- **Disturbance Harmonics at 10 Hz, 20 Hz, and 30 Hz:** Fall directly inside the 0–30 Hz useful physiological band.
- **Motion Artifact Band (0.5–2.0 Hz):** Broad spectrum that directly overlaps the cardiac fundamental ($0.8\text{–}2.5\,\mathrm{Hz}$, corresponding to 50–150 bpm).

#### 2. What a Digital Filter CAN Remove
- Disturbance harmonics above 30 Hz (40, 50, 60, 70, 80, 90, 100 Hz) can be cleanly eliminated with a sharp digital lowpass filter at 30–35 Hz.
- Baseline drift below 0.1 Hz can be eliminated with a highpass filter.

#### 3. What a Digital Filter MIGHT DAMAGE
- A digital notch filter at 10 Hz excises the disturbance, but it also excises legitimate physiological harmonics, distorting the systolic upstroke slope ($dP/dt_{\max}$).
- Linear filtering of the 0.5–2.0 Hz band removes motion artifact but inevitably destroys the pulse fundamental itself, causing catastrophic heart rate tracking errors.

#### 4. Nyquist & The Absence of an Analog Prefilter (Crucial Distinction)
- At $F_s = 200\,\mathrm{Hz}$, the Nyquist limit is strictly $100\,\mathrm{Hz}$.
- **Specified In-Band Disturbance:** The prompt explicitly specifies a 10 Hz disturbance and its harmonics within the 0–100 Hz band.
- **Unspecified Out-of-Band Energy (>100 Hz):** Because there is **NO analog prefilter before the ADC**, any external energy above 100 Hz (e.g. ambient lighting flicker at 120 Hz, switching power supply ripple at >100 Hz, or electro-surgical interference) folds back (aliases) into the 0–100 Hz digital spectrum:
  $$f_{\text{alias}} = |f_{\text{input}} - k \cdot 200|$$
  For example, a 120 Hz ambient flicker folds to $|120 - 200| = 80\,\mathrm{Hz}$. A 190 Hz tone folds to $|190 - 200| = 10\,\mathrm{Hz}$, directly mimicking the 10 Hz disturbance. A 201 Hz tone folds to $1\,\mathrm{Hz}$, directly corrupting the pulse fundamental! Once sampled, aliased noise is mathematically indistinguishable from real physiological signals.

#### 5. What Must Be Prevented or Measured Earlier in the Chain
- **Hardware Anti-Aliasing (Non-Negotiable):** An analog lowpass filter (e.g. 2nd-order Sallen-Key, $f_c \approx 35\text{–}40\,\mathrm{Hz}$) must precede the ADC to guarantee $>40\,\mathrm{dB}$ attenuation at frequencies $>100\,\mathrm{Hz}$.
- **Optical & Mechanical Design:** Optical baffling to block ambient light flicker and mechanical form-factor design to stabilize skin-sensor contact.
- **Sensor Motion Reference:** A 3-axis accelerometer co-located with the optical sensor to provide a reference signal for multi-channel adaptive noise cancellation (e.g. Normalized Least Mean Squares, NLMS).

#### 6. Filter Prioritization Ranking
1. **Priority 1 (Hardware):** Analog anti-aliasing lowpass filter before the ADC.
2. **Priority 2 (Firmware/Software):** Narrowband adaptive notch filter at 10 Hz (with minimal notch bandwidth $\Delta f \le 0.5\,\mathrm{Hz}$ to preserve adjacent harmonics).
3. **Priority 3 (Software):** Multi-channel adaptive motion cancellation (NLMS) using accelerometer reference signals.
"""))

# ── Cell 13: Case 2 Fault Chain ────────────────────────────────────────────
cells.append(md(r"""
## Cell 12 — Case 2: Fault-Chain Analysis Across the Acquisition Chain

**Declared Hardware Assumptions:**  
We assume a reflective optical photoplethysmogram sensor (green LED at 530 nm and silicon PIN photodiode) operating in a battery-powered wearable device.  
Simplified acquisition chain:  
$$\text{Light/Tissue/Contact} \rightarrow \text{Photodiode \& TIA} \rightarrow \text{Analog Filter} \rightarrow \text{ADC Sampling} \rightarrow \text{Firmware Buffering} \rightarrow \text{Data Packets} \rightarrow \text{Software Processing} \rightarrow \text{Event Decisions}$$

---

### Observation 1: S3 — Broadband High-Frequency Noise (9.36% Power >30 Hz)

#### (a) Two Plausible Fault Locations at Different Stages:
1. **Stage 2 (Optical Sensor & TIA):** Excessive thermal (Johnson-Nyquist) noise in high-value TIA feedback resistor ($R_f > 1\,\mathrm{M}\Omega$) combined with photodiode junction capacitance causing high-frequency gain peaking.
2. **Stage 4 (ADC & Sampling Reference):** Missing decoupling capacitor on ADC reference voltage pin ($V_{\text{ref}}$ rail jitter) or ADC input impedance mismatch causing quantization bit fluttering.

#### (b) Evidence to Request to Distinguish Them:
- Request oscilloscope captures at the physical analog TIA output pin vs. the ADC input pin, and inspect raw ADC register dumps.
- If the analog signal at the ADC pin is quiet but digital counts flutter $\rightarrow$ Stage 4 (ADC). If the TIA analog pin itself is noisy $\rightarrow$ Stage 2 (TIA).

#### (c) Hardware/Firmware Action & Software Safe-Failure Rule:
- *Hardware Action:* Add a passive RC low-pass pole ($R = 1\,\mathrm{k}\Omega, C = 4.7\,\mathrm{nF} \rightarrow f_c \approx 34\,\mathrm{Hz}$) directly before the ADC input pin; add guard ring shielding to photodiode traces.
- *Software Rule:* Compute high-frequency spectral ratio $\rho_{\text{HF}} = P_{>30\,\mathrm{Hz}} / P_{\text{total}}$. If $\rho_{\text{HF}} > 5.0\%$, assert `FLAG_EXCESSIVE_HF_NOISE`, restrict outputs to narrow-bandpass heart rate, and suppress morphology metrics.

#### (d) Verification Test:
Measure an artificial optical phantom (stationary LED calibrator) across temperature extremes ($0^\circ\mathrm{C}\text{ to }45^\circ\mathrm{C}$). Confirm HF power fraction remains $<0.10\%$.

---

### Observation 2: S5 — Missing Packets 20 & 21 (200 Samples Lost, $t \in [10.0, 11.0]\,\mathrm{s}$)

#### (a) Two Plausible Fault Locations at Different Stages:
1. **Stage 5 (Firmware Buffering & Task Scheduling):** Microcontroller ring buffer overflow caused by interrupt starvation (e.g. flash memory erase/write or BLE advertising burst blocking DMA transfer).
2. **Stage 6 (Data Packets & Wireless Transport):** Packet drop over wireless transport (Bluetooth Low Energy or UDP) lacking sequence acknowledgment and retransmission (ARQ).

#### (b) Evidence to Request to Distinguish Them:
- Request microcontroller internal error counters (`dma_overflow_count`, `buffer_full_count`) and Bluetooth transport packet ACK/NACK logs.
- If the transmitter logged sequence numbers 20 and 21 but the receiver did not see them $\rightarrow$ Stage 6 (Transport). If the transmitter internal queue shows dropped frames $\rightarrow$ Stage 5 (Firmware).

#### (c) Hardware/Firmware Action & Software Safe-Failure Rule:
- *Hardware/Firmware Action:* Increase DMA ring buffer depth, implement double-buffering, and enable transport packet retransmission.
- *Software Rule:* Enforce packet sequence continuity check. If $\Delta \text{seq} > 1$, insert exact number of `NaN` samples ($100 \times (\Delta \text{seq} - 1)$) and assert `FLAG_DATA_GAP_ACTIVE`. Strictly forbid bridging or interpolating IBI calculations across gaps $>250$ ms.

#### (d) Verification Test:
Run an 8-hour communication stress-test under 100% bus utilization (maximum BLE advertising rate and simultaneous flash writes). Verify zero dropped packets over $10^6\text{ packets}$.

---

### Priority Action Checklist (The First Three Checks):
1. **Check 1 (Packet Transport Logs):** Inspect firmware buffer drop counters and BLE ACK/NACK logs to isolate why packets 20–21 dropped in S5.
2. **Check 2 (Analog Signal Path Probing):** Measure the physical TIA output pin on S3 with an oscilloscope to establish whether noise originates before or inside the ADC.
3. **Check 3 (Firmware Gap Flagging):** Implement immediate firmware sequence gap detection to guarantee missing packets are injected as explicit `NaN`s rather than joined seamlessly.

---

### Team Recommendation (3–5 Sentences):
> All five recordings exhibit an intact underlying cardiac rhythm around ~71 bpm, but S3 is severely degraded by stationary broadband electronic noise and S5 contains an unannounced 1-second transmission drop (200 samples). It is presently uncertain whether the S3 disturbance originates in the transimpedance amplifier or ADC reference rail, and whether S5 dropped packets at the sensor buffer or over the RF transmission link. Under no circumstances should pulse rate, peak timing, or blood volume metrics be reported across the S5 gap interval ($t \in [10.0, 11.0]\,\mathrm{s}$), and morphological indices must not be reported on raw S3 without bandpass filtering. Our immediate next experiment is to probe the analog TIA output pin on the benchtop to locate the noise injection point and run an 8-hour communication stress-test on the firmware buffer.
"""))

# ── Cell 14: Case 3 Judgment ───────────────────────────────────────────────
cells.append(md(r"""
## Cell 13 — Case 3: Two Short Judgment Situations

---

### Situation A — Request to Hide a Low-Quality Flag Before a Demonstration

**My response (2–3 sentences):**  
I would refuse to hide the quality flag and keep it clearly visible on the demo display. In physiological monitoring, suppressing a validity flag transforms an honest system limitation into a patient-safety hazard, as clinicians or downstream algorithms would mistake corrupted noise artifacts for true cardiovascular events. I would explain to the team that transparently showcasing our robust quality index (e.g. displaying *"Signal Quality Low — Motion Detected / Recalibrating"* rather than erratic heart rates) demonstrates engineering maturity, builds regulatory credibility, and showcases superior algorithmic safety to investors and clinical partners.

---

### Situation B — Mentor Points Out Filter Comparison Excluded Difficult Samples

**My response (2–3 sentences):**  
I would immediately write a regression script to evaluate the filter across the entire dataset—including all noisy, clipped, and gap-adjacent epochs—and compute the full error distribution without selective filtering. If the mentor's concern is substantiated and the filter fails on difficult sections (e.g. causing edge ringing across gaps or hallucinating pulses in noise), I would immediately withdraw the universal performance claim, document the specific failure boundaries in our technical report, and reframe the filter's operational envelope as conditionally valid only when minimum input SNR thresholds are satisfied.
"""))

# ── Cell 15: Final Summary ────────────────────────────────────────────────
cells.append(md(r"""
## Cell 14 — Summary and Deliverables Verification

| Deliverable | Status | Verification Path |
| :--- | :---: | :--- |
| **Raw time-series plots (all 5)** | ✅ Complete | `outputs/fig1_raw_timeseries.png` |
| **Welch PSD comparison** | ✅ Complete | `outputs/fig2_psd_comparison.png` |
| **Spectrograms (S1, S3, S4, S5)** | ✅ Complete | `outputs/fig3_spectrograms.png` |
| **Autocorrelation + Local RMS** | ✅ Complete | `outputs/fig4_autocorrelation.png`, `outputs/fig4b_local_rms.png` |
| **FIR filter response** | ✅ Complete | `outputs/fig5_filter_response.png` |
| **Before/After filtering (S3)** | ✅ Complete | `outputs/fig6_before_after_filter.png` |
| **Peak comparison + morphology table** | ✅ Complete | `outputs/fig7_peak_comparison.png`, `outputs/fig7b_psd_raw_vs_filt.png` |
| **Q1C spectrum sketch** | ✅ Complete | `outputs/fig8_q1c_spectrum_sketch.png` |
| **Q1A observations & hypotheses** | ✅ Complete | Cell 6 |
| **Q1B written evaluation** | ✅ Complete | Cell 10 |
| **Q1C written explanation** | ✅ Complete | Cell 11 |
| **Case 2 fault-chain analysis** | ✅ Complete | Cell 12 |
| **Case 3 judgment situations** | ✅ Complete | Cell 13 |
| **Final Corrections & Stationarity** | ✅ Complete | Cell 15 |
| **AI-use disclosure** | ✅ Complete | Header Cell |
| **`ppg_utils.py` module** | ✅ Complete | `src/ppg_utils.py` |
| **Standalone run script** | ✅ Complete | `src/run_analysis.py` |
"""))

# ── Cell 15: Final Corrections & Technical Clarifications ─────────────────
cells.append(md(r"""
## Cell 15 — Final Corrections & Methodological Clarifications

### 15.1 — Interpretation of Fig. 4b Local RMS vs. Noise Stationarity
- **Pulse-Dominated Total-Signal RMS:** Fig. 4b plots the rolling root-mean-square over 1-second sliding windows of the total raw signal ($x[n]$) for S1 and S3. Because a 1-second window encompasses one complete cardiac cycle ($\approx 0.84\,\mathrm{s}$ period), the calculated RMS is overwhelmingly dominated by large pulsatile waveform excursions ($\approx 1\text{--}2\,\mathrm{mV}$ peak-to-peak) rather than isolating the background noise floor. Consequently, the local RMS trajectory in Fig. 4b fluctuates with pulse amplitude dynamics and does **not** establish noise stationarity.
- **Narrowband Interference and True Stationarity:** The stationarity of interference is instead established in the frequency and time-frequency domains. **The 20 Hz, 60 Hz and 100 Hz lines in Fig 2 are stationary in Fig 3 and suggest narrowband interference.** In the Welch PSD (Fig. 2) and STFT spectrograms (Fig. 3), these discrete spectral lines persist continuously across the full 30 seconds without transient burst envelopes, characteristic of stationary interference from power-line harmonics (60 Hz), switching clock ripple (20 Hz), and optical/electronic artifacts rather than muscular tremor.

### 15.2 — S5 Signal Quality & Integrity Clarifications
- Recording S5 is **not** pristine. In addition to the missing 1.0-second data gap at $t \in [10.0, 11.0]\,\mathrm{s}$ (missing packet sequences 20 and 21, preserved strictly as `NaN`), S5 exhibits:
  1. A transient distortion burst around 18.5 seconds.
  2. Repeated flat plateaus with constant consecutive values (e.g., 20 consecutive samples of $0.7210\,\mathrm{a.u.}$ at $18.50\,\mathrm{s}$, 44 consecutive samples of $0.7210\,\mathrm{a.u.}$ at $19.255\,\mathrm{s}$, and 42 consecutive samples of $0.6349\,\mathrm{a.u.}$ at $29.745\,\mathrm{s}$), indicating sensor clamping or ADC freeze.
- Consequently, S5 requires segment-level validation and masking beyond simply isolating the transmission gap.

### 15.3 — Filter Limitations & Ground Truth Boundaries (Q1B)
- **Quantitative Filter Metrics:** On recording S3, the 201-tap linear-phase FIR bandpass filter (0.5–5.0 Hz, zero-phase `filtfilt`) produced:
  - **Amplitude Change:** **$-48.65\%$** mean attenuation across matched pulses.
  - **Timing Shift:** Mean shift of **$+7.08\,\mathrm{ms}$**, but with a maximum absolute timing shift of **$45.00\,\mathrm{ms}$** (Pulse #30).
- **No Claim of Universal Success:** The filter is **not** universally successful. While it effectively eliminates out-of-band high-frequency noise spikes, the substantial $-48.65\%$ amplitude loss and individual timing deviations up to $45\,\mathrm{ms}$ represent significant morphological distortion. In clinical applications requiring pulse transit time (PTT) or contour analysis, this magnitude of distortion can introduce unacceptable clinical errors.
- **No Ground Truth Claim:** We do **not** claim that detected peaks are confirmed genuine beats without independent ground truth. While the 36 detected peaks correlate with the $70.6\,\mathrm{bpm}$ autocorrelation fundamental and exhibit a regular $0.838\,\mathrm{s}$ inter-beat interval, they remain algorithmic estimates. In the absence of simultaneous reference ECG (R-wave gold standard) or invasive arterial line ground truth, detected peaks cannot be certified as genuine physiological cardiac events.
"""))

# ─────────────────────────────────────────────
#  WRITE NOTEBOOK
# ─────────────────────────────────────────────
nb = {
    "nbformat": 4,
    "nbformat_minor": 5,
    "metadata": {
        "kernelspec": {
            "display_name": "Python 3",
            "language": "python",
            "name": "python3"
        },
        "language_info": {
            "name": "python",
            "version": "3.9.6"
        }
    },
    "cells": cells
}

out_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "analysis.ipynb")
with open(out_path, "w") as f:
    json.dump(nb, f, indent=1)

print(f"Notebook written to: {out_path}")
print(f"  Cells: {len(cells)}")
