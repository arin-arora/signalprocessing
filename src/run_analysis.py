#!/usr/bin/env python3
"""
run_analysis.py
===============
Standalone script that reproduces every figure and printed result from
analysis.ipynb without requiring a Jupyter server.

Usage:
    cd mayacardio-signal-assignment
    python3 src/run_analysis.py

Outputs go to ./outputs/
"""

import sys, os, json, warnings
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")   # non-interactive backend for script execution
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from scipy import signal as sp_signal

warnings.filterwarnings("ignore", category=RuntimeWarning)

# ── Path setup ────────────────────────────────────────────────────────────
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT       = os.path.dirname(SCRIPT_DIR)
SRC        = SCRIPT_DIR
sys.path.insert(0, SRC)

import ppg_utils as pu

DATA_PATH   = os.path.join(ROOT, "candidate_ppg_packets.json")
OUTPUTS_DIR = os.path.join(ROOT, "outputs")
os.makedirs(OUTPUTS_DIR, exist_ok=True)

COLORS = ["#2196F3", "#4CAF50", "#FF5722", "#9C27B0", "#FF9800"]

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

def save(fig, name):
    path = os.path.join(OUTPUTS_DIR, name)
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    print(f"  ✓  Saved {name}")
    return path

# ══════════════════════════════════════════════════════════════════════════
print("\n=== [1] Load and Validate Dataset ===")
# ══════════════════════════════════════════════════════════════════════════

raw  = pu.load_ppg_json(DATA_PATH)
meta = pu.validate_global_metadata(raw)
recs = pu.load_all_recordings(raw)
FS   = meta["fs"]
RECORDING_COLORS = dict(zip(["S1","S2","S3","S4","S5"], COLORS))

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
        "ID":           r["id"],
        "Packets":      r["n_packets"],
        "Actual N":     r["actual_n"],
        "Expected N":   meta["expected_n"],
        "NaN samples":  r["stats"]["n_nan"],
        "Missing seqs": str(r["missing_seqs"]) if r["missing_seqs"] else "—",
        "Index gaps":   str(r["gap_ranges"])    if r["gap_ranges"]   else "—",
        "TS rule viol": len(cont["ts_rule_violations"]),
        "Inter-pkt gap": ts_jumps_str,
        "Min":  round(r["stats"]["min"],  4),
        "Max":  round(r["stats"]["max"],  4),
        "Mean": round(r["stats"]["mean"], 4),
        "Std":  round(r["stats"]["std"],  4),
    })
df_inv = pd.DataFrame(rows).set_index("ID")
print(df_inv.to_string())

# Verify S5 gap
s5 = next(r for r in recs if r["id"] == "S5")
assert s5["missing_seqs"] == [20, 21], "S5 missing seqs mismatch — verify data"
assert s5["actual_n"] == 5800,         "S5 sample count mismatch — verify data"
assert s5["gap_ranges"] == [(2000, 2200)], "S5 gap range mismatch — verify data"
print("\n  ✓  S5 gap confirmed: seqs [20,21], samples 2000-2199 (NaN), gap_range=[(2000, 2200)], actual_n=5800")

# ══════════════════════════════════════════════════════════════════════════
print("\n=== [2] Fig 1 — Raw Time-Series ===")
# ══════════════════════════════════════════════════════════════════════════

fig, axes = plt.subplots(5, 1, figsize=(14, 13), sharex=True)
fig.suptitle("Fig 1 — Raw PPG Streams S1–S5 (unmodified, no preprocessing)",
             fontsize=13, fontweight="bold", y=1.002)

for ax, r in zip(axes, recs):
    color = RECORDING_COLORS[r["id"]]
    ax.plot(r["t"], r["signal"], color=color, lw=0.55, alpha=0.9)
    for gs, ge in r["gap_ranges"]:
        ax.axvspan(gs/FS, ge/FS, color="crimson", alpha=0.25)
        ax.text((gs+ge)/(2*FS), 2.4, "GAP\n(NaN)", ha="center",
                fontsize=6.5, color="crimson", fontweight="bold", va="top")
    ax.set_ylabel(f"{r['id']}\n(a.u.)", fontsize=9)
    ax.set_ylim(-0.7, 2.7)
    note = (f"N={r['actual_n']}  mean={r['stats']['mean']:.3f}  "
            f"std={r['stats']['std']:.3f}")
    if r["missing_seqs"]:
        note += f"  | ⚠ missing pkts {r['missing_seqs']}"
    ax.text(0.01, 0.97, note, transform=ax.transAxes, fontsize=7,
            va="top", color="dimgray")

axes[-1].set_xlabel("Time (s)", fontsize=10)
plt.tight_layout()
save(fig, "fig1_raw_timeseries.png")

# ══════════════════════════════════════════════════════════════════════════
print("\n=== [3] Fig 2 — Welch PSD ===")
# ══════════════════════════════════════════════════════════════════════════

psd_cache = {}
power_rows = []
for r in recs:
    freqs, psd = pu.compute_welch(r["signal"], FS, nperseg=512)
    psd_cache[r["id"]] = (freqs, psd)
    ps = pu.power_summary(freqs, psd)
    power_rows.append({
        "ID": r["id"],
        "DC <0.1Hz (%)":                       round(ps["dc"]["frac_pct"],     1),
        "Fundamental + motion (0.5–2 Hz) (%)": round(ps["fundamental_and_motion"]["frac_pct"], 1),
        "Pulse 0.5-5Hz (%)":                   round(ps["pulse"]["frac_pct"],  1),
        "Mid 5-30Hz (%)":     round(ps["mid"]["frac_pct"],    1),
        "HF >30Hz (%)":       round(ps["hf"]["frac_pct"],     1),
    })

fig, axes = plt.subplots(1, 2, figsize=(14, 5))
fig.suptitle("Fig 2 — Welch PSD (200 Hz, Hann window, nperseg=512)",
             fontsize=12, fontweight="bold")

for r in recs:
    f, p = psd_cache[r["id"]]
    axes[0].semilogy(f, p, color=RECORDING_COLORS[r["id"]], lw=1.2,
                     label=r["id"], alpha=0.85)
    axes[1].semilogy(f, p, color=RECORDING_COLORS[r["id"]], lw=1.4,
                     label=r["id"], alpha=0.85)

axes[0].axvspan(30, 100, color="tomato", alpha=0.07, label="HF >30 Hz")
axes[0].set_xlim(0, 100); axes[0].set_ylim(1e-6, 1)
axes[0].set_xlabel("Frequency (Hz)"); axes[0].set_ylabel("PSD (a.u.²/Hz)")
axes[0].set_title("Full spectrum 0–100 Hz"); axes[0].legend(fontsize=8)

axes[1].axvspan(0.5, 5, color="steelblue", alpha=0.08, label="Pulse band 0.5–5 Hz")
axes[1].set_xlim(0, 15); axes[1].set_ylim(1e-5, 1)
axes[1].set_xlabel("Frequency (Hz)"); axes[1].set_ylabel("PSD (a.u.²/Hz)")
axes[1].set_title("Zoomed 0–15 Hz"); axes[1].legend(fontsize=8)

plt.tight_layout()
save(fig, "fig2_psd_comparison.png")

df_power = pd.DataFrame(power_rows).set_index("ID")
print(df_power.to_string())

# Verify HF anomalies
assert df_power.loc["S3", "HF >30Hz (%)"] > 5, "S3 HF power check failed"
assert df_power.loc["S1", "HF >30Hz (%)"] < 1, "S1 HF power check failed"
print("\n  ✓  S3 HF power confirmed elevated; S1 baseline confirmed clean")

# ══════════════════════════════════════════════════════════════════════════
print("\n=== [4] Fig 3 — Spectrograms ===")
# ══════════════════════════════════════════════════════════════════════════

targets = ["S1", "S3", "S4", "S5"]
fig, axes = plt.subplots(4, 1, figsize=(14, 14))
fig.suptitle("Fig 3 — Spectrograms (nperseg=256, noverlap=128, Hann)",
             fontsize=12, fontweight="bold")

for ax, tid in zip(axes, targets):
    r = next(x for x in recs if x["id"] == tid)
    t_s, f_s, Sxx_db = pu.compute_spectrogram(r["signal"], FS, nperseg=256)
    im = ax.pcolormesh(t_s, f_s, Sxx_db, shading="gouraud",
                        cmap="inferno", vmin=-60, vmax=10)
    ax.set_ylim(0, 50)
    ax.set_ylabel("Freq (Hz)", fontsize=9)
    ax.set_title(f"{tid}", fontsize=10, loc="left", fontweight="bold")
    plt.colorbar(im, ax=ax, label="dB", fraction=0.015, pad=0.01)
    ax.axhline(30, color="cyan", lw=0.8, linestyle="--")
    ax.text(29.5, 31.5, "30 Hz", color="cyan", fontsize=7)
    for gs, ge in r["gap_ranges"]:
        ax.axvspan(gs/FS, ge/FS, color="white", alpha=0.4)
        ax.text((gs+ge)/(2*FS), 44, "GAP", ha="center",
                fontsize=7, color="white", fontweight="bold")

axes[-1].set_xlabel("Time (s)", fontsize=10)
plt.tight_layout()
save(fig, "fig3_spectrograms.png")

# ══════════════════════════════════════════════════════════════════════════
print("\n=== [5] Fig 4 — Autocorrelation + Local RMS ===")
# ══════════════════════════════════════════════════════════════════════════

fig, axes = plt.subplots(5, 1, figsize=(14, 12), sharex=True)
fig.suptitle("Fig 4 — Normalised Autocorrelation (lags 0–3 s)",
             fontsize=12, fontweight="bold")

hr_rows = []
for ax, r in zip(axes, recs):
    x = r["signal"].copy()
    x[np.isnan(x)] = float(np.nanmean(x))
    x -= np.mean(x)
    ac = np.correlate(x, x, mode="full")
    ac = ac[len(ac)//2:]
    ac /= ac[0]
    lags = np.arange(len(ac)) / FS

    search_start, search_end = 40, 200
    peak_lag_idx = np.argmax(ac[search_start:search_end]) + search_start
    hr_est = 60.0 / (peak_lag_idx / FS)

    ax.plot(lags[:600], ac[:600], color=RECORDING_COLORS[r["id"]], lw=1.0)
    ax.axvline(peak_lag_idx/FS, color="red", lw=1.2, linestyle="--",
               label=f"Peak lag {peak_lag_idx/FS:.3f} s → {hr_est:.1f} bpm")
    ax.set_ylabel(r["id"], fontsize=9); ax.legend(fontsize=7, loc="upper right")
    ax.set_ylim(-0.6, 1.05)
    hr_rows.append({"ID": r["id"],
                    "AC peak lag (s)": round(peak_lag_idx/FS, 3),
                    "Est. HR (bpm)":   round(hr_est, 1)})

axes[-1].set_xlabel("Lag (s)", fontsize=10)
plt.tight_layout()
save(fig, "fig4_autocorrelation.png")

print(pd.DataFrame(hr_rows).set_index("ID").to_string())

# Local RMS
WIN = int(FS)  # 1-second window
fig2, ax2 = plt.subplots(figsize=(14, 4))
fig2.suptitle("Fig 4b — Local RMS (1-second windows): S3 vs. S1",
              fontsize=11, fontweight="bold")
for rid in ["S1", "S3"]:
    r = next(x for x in recs if x["id"] == rid)
    n_wins = len(r["signal"]) // WIN
    t_win  = np.arange(n_wins) + 0.5
    rms    = np.array([
        np.sqrt(np.nanmean(r["signal"][i*WIN:(i+1)*WIN]**2))
        for i in range(n_wins)
    ])
    ax2.plot(t_win, rms, marker="o", ms=4, label=rid,
             color=RECORDING_COLORS[rid])

ax2.set_xlabel("Window centre (s)"); ax2.set_ylabel("RMS (a.u.)")
ax2.legend(); plt.tight_layout()
save(fig2, "fig4b_local_rms.png")

# ══════════════════════════════════════════════════════════════════════════
print("\n=== [6] Fig 5 — FIR Filter Design ===")
# ══════════════════════════════════════════════════════════════════════════

F_LOW, F_HIGH, NUMTAPS = 0.5, 5.0, 201
h = pu.design_bandpass_fir(F_LOW, F_HIGH, FS, numtaps=NUMTAPS)
w, H = sp_signal.freqz(h, worN=4096, fs=FS)

fig, axes = plt.subplots(1, 2, figsize=(13, 4))
fig.suptitle("Fig 5 — FIR Bandpass Filter (0.5–5 Hz, 201 taps, Hamming window)",
             fontsize=11, fontweight="bold")

mag_db = 20*np.log10(np.abs(H)+1e-12)
axes[0].plot(w, mag_db, color="#1976D2", lw=1.5)
axes[0].axvspan(F_LOW, F_HIGH, alpha=0.15, color="green", label="Passband 0.5–5 Hz")
axes[0].axhline(-3,  color="orange", lw=1, linestyle="--", label="−3 dB")
axes[0].axhline(-60, color="red",    lw=1, linestyle="--", label="−60 dB")
axes[0].set_xlim(0, 50); axes[0].set_ylim(-100, 5)
axes[0].set_xlabel("Frequency (Hz)"); axes[0].set_ylabel("Magnitude (dB)")
axes[0].set_title("Frequency response"); axes[0].legend(fontsize=8)

phase = np.unwrap(np.angle(H)) * 180 / np.pi
axes[1].plot(w, phase, color="#388E3C", lw=1.5)
axes[1].set_xlim(0, 10)
axes[1].set_xlabel("Frequency (Hz)"); axes[1].set_ylabel("Phase (degrees)")
axes[1].set_title("Phase response (passband region)")
plt.tight_layout()
save(fig, "fig5_filter_response.png")
print(f"  Filter group delay: {(NUMTAPS-1)//2} samples = {(NUMTAPS-1)/2/FS*1000:.1f} ms  "
      f"(cancelled by filtfilt)")

# ══════════════════════════════════════════════════════════════════════════
print("\n=== [7] Fig 6 — Before/After Filter (S3) ===")
# ══════════════════════════════════════════════════════════════════════════

s3     = next(r for r in recs if r["id"] == "S3")
s_raw  = s3["signal"].copy()
s_filt = pu.apply_filtfilt(h, s_raw)

T_START, T_END = 0.0, 10.0
idx_s, idx_e = int(T_START*FS), int(T_END*FS)
t_w   = s3["t"][idx_s:idx_e]
r_w   = s_raw [idx_s:idx_e]
f_w   = s_filt[idx_s:idx_e]

fig, axes = plt.subplots(2, 1, figsize=(14, 7), sharex=True)
fig.suptitle("Fig 6 — S3: Before / After FIR Bandpass Filtering (0 – 10 s)",
             fontsize=12, fontweight="bold")

axes[0].plot(t_w, r_w, color=RECORDING_COLORS["S3"], lw=0.65, alpha=0.9, label="Raw S3")
axes[0].set_ylabel("Amplitude (a.u.)"); axes[0].set_ylim(-0.8, 2.8)
axes[0].legend(fontsize=9); axes[0].set_title("Raw (unfiltered)", fontsize=10)

axes[1].plot(t_w, r_w, color=RECORDING_COLORS["S3"], lw=0.3, alpha=0.3, label="Raw (ghost)")
axes[1].plot(t_w, f_w, color="#E91E63", lw=1.1, label="Filtered (0.5–5 Hz FIR, zero-phase)")
axes[1].set_ylabel("Amplitude (a.u.)"); axes[1].set_ylim(-0.8, 2.8)
axes[1].set_xlabel("Time (s)"); axes[1].legend(fontsize=9)
axes[1].set_title("Filtered (zero-phase FIR bandpass 0.5–5 Hz)", fontsize=10)

plt.tight_layout()
save(fig, "fig6_before_after_filter.png")

# ══════════════════════════════════════════════════════════════════════════
print("\n=== [8] Fig 7 — Peak Detection and Morphology ===")
# ══════════════════════════════════════════════════════════════════════════

PROM_THRESH = 0.30

res_raw  = pu.detect_peaks(s_raw,  FS, min_hr_bpm=40, max_hr_bpm=150,
                             prominence_threshold=PROM_THRESH)
res_filt = pu.detect_peaks(s_filt, FS, min_hr_bpm=40, max_hr_bpm=150,
                             prominence_threshold=PROM_THRESH)

print(f"  Raw  peaks: {len(res_raw['peaks_idx'])}   "
      f"HR = {res_raw['hr_mean_bpm']:.1f} ± {res_raw['hr_std_bpm']:.1f} bpm")
print(f"  Filt peaks: {len(res_filt['peaks_idx'])}   "
      f"HR = {res_filt['hr_mean_bpm']:.1f} ± {res_filt['hr_std_bpm']:.1f} bpm")

# Build morphology table (matched peaks)
df_raw  = pd.DataFrame(pu.morphology_table(s_raw,  s3["t"], res_raw,  FS))
df_filt = pd.DataFrame(pu.morphology_table(s_filt, s3["t"], res_filt, FS))

matched = []
for i, row_f in df_filt.iterrows():
    diffs = np.abs(df_raw["peak_time_s"].values - row_f["peak_time_s"])
    best  = int(np.argmin(diffs))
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
            "ΔAmp (%)":           round(100*(val_f - val_r)/val_r, 1),
            "Width raw (s)":      round(float(row_r["width_s"]), 3),
            "Width filt (s)":     round(float(row_f["width_s"]), 3),
            "ΔWidth (ms)":        round((float(row_f["width_s"])-float(row_r["width_s"]))*1000, 1),
        })

df_match = pd.DataFrame(matched)
print("\n=== Morphology Comparison Table ===")
print(df_match.to_string(index=False))

print(f"\n  Timing: mean Δt = {df_match['Δt (ms)'].mean():.2f} ms, "
      f"std = {df_match['Δt (ms)'].std():.2f} ms, "
      f"max |Δt| = {df_match['Δt (ms)'].abs().max():.2f} ms")
print(f"  Amplitude: mean ΔAmp = {df_match['ΔAmp (%)'].mean():.2f}%")
print(f"  Width:  mean ΔWidth = {df_match['ΔWidth (ms)'].mean():.2f} ms "
      f"(treat as directional only)")

# Annotated plot – 2-7 s window
WS, WE = int(2.0*FS), int(7.0*FS)
t_wp   = s3["t"][WS:WE]
r_wp   = s_raw [WS:WE]
f_wp   = s_filt[WS:WE]

def peaks_in(arr, s, e): return arr[(arr >= s) & (arr < e)] - s

pr_wp = peaks_in(res_raw["peaks_idx"],  WS, WE)
pf_wp = peaks_in(res_filt["peaks_idx"], WS, WE)

fig, (ax_r, ax_f) = plt.subplots(2, 1, figsize=(14, 7), sharex=True)
fig.suptitle("Fig 7 — S3: Peak Detection Before / After Filtering (2–7 s)",
             fontsize=12, fontweight="bold")

ax_r.plot(t_wp, r_wp, color=RECORDING_COLORS["S3"], lw=0.75, label="Raw S3")
ax_r.plot(t_wp[pr_wp], r_wp[pr_wp], "v", color="red", ms=7, zorder=5,
           label=f"Peaks detected (n={len(pr_wp)})")
ax_r.set_ylabel("a.u."); ax_r.legend(fontsize=8); ax_r.set_title("Raw")
ax_r.set_ylim(-0.6, 2.6)

ax_f.plot(t_wp, f_wp, color="#E91E63", lw=1.1, label="Filtered (0.5–5 Hz)")
ax_f.plot(t_wp[pf_wp], f_wp[pf_wp], "v", color="darkred", ms=7, zorder=5,
           label=f"Peaks detected (n={len(pf_wp)})")
ax_f.set_ylabel("a.u."); ax_f.set_xlabel("Time (s)")
ax_f.legend(fontsize=8); ax_f.set_title("Filtered (zero-phase FIR)")
ax_f.set_ylim(-0.6, 2.6)

plt.tight_layout()
save(fig, "fig7_peak_comparison.png")

# PSD: raw vs. filtered S3 vs. S1 reference
f_r, p_r  = pu.compute_welch(s_raw,  FS)
f_f, p_f  = pu.compute_welch(s_filt, FS)
s1 = next(r for r in recs if r["id"] == "S1")
f_s1, p_s1 = pu.compute_welch(s1["signal"], FS)

ps_raw  = pu.power_summary(f_r, p_r)
ps_filt = pu.power_summary(f_f, p_f)

print("\n=== Band Power Before / After Filtering (S3) ===")
print(f"  {'Band':<24} {'Raw (%)':>10} {'Filtered (%)':>14}")
for b in ["dc", "fundamental_and_motion", "pulse", "mid", "hf"]:
    print(f"  {b:<24} {ps_raw[b]['frac_pct']:>9.2f}  {ps_filt[b]['frac_pct']:>13.2f}")

fig2, ax3 = plt.subplots(figsize=(11, 4))
ax3.semilogy(f_r,  p_r,  color=RECORDING_COLORS["S3"], lw=1.1, alpha=0.85, label="Raw S3")
ax3.semilogy(f_f,  p_f,  color="#E91E63", lw=1.5, alpha=0.9,  label="Filtered S3 (0.5–5 Hz)")
ax3.semilogy(f_s1, p_s1, color=RECORDING_COLORS["S1"], lw=1.0, linestyle=":", alpha=0.7,
             label="S1 (reference clean)")
ax3.axvspan(0.5, 5, color="green", alpha=0.08, label="Passband 0.5–5 Hz")
ax3.set_xlim(0, 60); ax3.set_xlabel("Frequency (Hz)"); ax3.set_ylabel("PSD (a.u.²/Hz)")
ax3.set_title("Fig 7b — PSD: Raw S3 vs. Filtered S3 vs. S1 reference")
ax3.legend(fontsize=8); plt.tight_layout()
save(fig2, "fig7b_psd_raw_vs_filt.png")

# ══════════════════════════════════════════════════════════════════════════
print("\n=== [9] Fig 8 — Q1C Spectrum Sketch ===")
# ══════════════════════════════════════════════════════════════════════════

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
save(fig, "fig8_q1c_spectrum_sketch.png")

# ══════════════════════════════════════════════════════════════════════════
print("\n=== [10] Final Verification ===")
# ══════════════════════════════════════════════════════════════════════════

expected_figs = [
    "fig1_raw_timeseries.png",
    "fig2_psd_comparison.png",
    "fig3_spectrograms.png",
    "fig4_autocorrelation.png",
    "fig4b_local_rms.png",
    "fig5_filter_response.png",
    "fig6_before_after_filter.png",
    "fig7_peak_comparison.png",
    "fig7b_psd_raw_vs_filt.png",
    "fig8_q1c_spectrum_sketch.png",
]

print("\n=== Output Files ===")
all_ok = True
for fname in expected_figs:
    path = os.path.join(OUTPUTS_DIR, fname)
    if os.path.exists(path):
        size = os.path.getsize(path)
        print(f"  ✓  {fname}   ({size:,} bytes)")
    else:
        print(f"  ✗  MISSING: {fname}")
        all_ok = False

if all_ok:
    print("\n✅  All outputs generated successfully.")
else:
    print("\n❌  Some outputs missing — review errors above.")

print(f"\nOutputs directory: {OUTPUTS_DIR}")
