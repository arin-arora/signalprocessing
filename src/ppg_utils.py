"""
ppg_utils.py – Reusable Signal Processing Helpers for MayaCardio Assessment
===========================================================================
Independent V2 implementation with reproducible time-domain event detection,
corrected FIR/IIR filter designs, peak matching, and NaN-safe processing.
All functions are pure with explicit parameters and return types.
"""

import json
import numpy as np
from scipy import signal as sp_signal


# ─────────────────────────────────────────────────────────────────────────────
#  1. DATA LOADING AND METADATA VALIDATION
# ─────────────────────────────────────────────────────────────────────────────

def load_ppg_json(path: str) -> dict:
    """Load and return the raw JSON dict. Does not modify the file."""
    with open(path, "r") as f:
        return json.load(f)


def validate_global_metadata(data: dict) -> dict:
    """Check top-level fields and return verified metadata facts."""
    required = [
        "schema_version", "sampling_rate_hz", "duration_s",
        "expected_samples_per_recording", "unit", "time_rule", "recordings"
    ]
    missing = [k for k in required if k not in data]
    if missing:
        raise ValueError(f"Missing top-level keys in dataset: {missing}")

    return {
        "schema_version": data["schema_version"],
        "fs": float(data["sampling_rate_hz"]),
        "duration_s": float(data["duration_s"]),
        "expected_n": int(data["expected_samples_per_recording"]),
        "unit": data["unit"],
        "time_rule": data["time_rule"],
        "n_recordings": len(data["recordings"]),
    }


def flatten_recording(rec: dict, expected_n: int, fs: float) -> dict:
    """
    Flatten all packets in one recording into a 1-D signal array.
    Missing packet intervals are strictly filled with NaN so that real samples
    are never joined silently across gaps.
    """
    packets = rec["packets"]
    seqs = [pk["sequence"] for pk in packets]
    seq_set = set(seqs)
    seq_min, seq_max = min(seqs), max(seqs)
    missing_seqs = [s for s in range(seq_min, seq_max + 1) if s not in seq_set]

    all_fsi = [pk["first_sample_index"] for pk in packets]
    all_sc  = [pk["sample_count"] for pk in packets]
    max_end = max(fsi + sc for fsi, sc in zip(all_fsi, all_sc))
    array_len = max(expected_n, max_end)

    out = np.full(array_len, np.nan, dtype=np.float64)
    for pk in packets:
        fsi = pk["first_sample_index"]
        vals = np.array(pk["values"], dtype=np.float64)
        out[fsi: fsi + len(vals)] = vals

    nan_mask = np.isnan(out)
    gap_ranges = []
    if np.any(nan_mask):
        nan_indices = np.where(nan_mask)[0]
        splits = np.where(np.diff(nan_indices) > 1)[0]
        starts = np.insert(nan_indices[splits + 1], 0, nan_indices[0])
        ends = np.append(nan_indices[splits] + 1, nan_indices[-1] + 1)
        gap_ranges = [(int(s), int(e)) for s, e in zip(starts, ends)]

    t = np.arange(array_len, dtype=np.float64) / fs
    real_mask = ~np.isnan(out)

    stats = {
        "n_real": int(real_mask.sum()),
        "n_nan": int((~real_mask).sum()),
        "min": float(np.nanmin(out)),
        "max": float(np.nanmax(out)),
        "mean": float(np.nanmean(out)),
        "std": float(np.nanstd(out)),
        "p5": float(np.nanpercentile(out, 5)),
        "p25": float(np.nanpercentile(out, 25)),
        "p50": float(np.nanpercentile(out, 50)),
        "p75": float(np.nanpercentile(out, 75)),
        "p95": float(np.nanpercentile(out, 95)),
    }

    return {
        "id": rec["recording_id"],
        "signal": out,
        "t": t,
        "n_packets": len(packets),
        "missing_seqs": missing_seqs,
        "gap_ranges": gap_ranges,
        "actual_n": int(real_mask.sum()),
        "stats": stats,
    }


def load_all_recordings(data: dict) -> list:
    """Return a list of flattened recording dicts for every recording in data."""
    meta = validate_global_metadata(data)
    return [flatten_recording(rec, meta["expected_n"], meta["fs"])
            for rec in data["recordings"]]


def check_packet_continuity(rec: dict) -> dict:
    """
    Verify packet-level continuity, intra-packet timestamp rules, and index jumps.
    """
    packets = sorted(rec["packets"], key=lambda p: p["sequence"])
    index_jumps = []
    ts_rule_violations = []
    inter_packet_ts_jumps = []
    prev_end = None
    prev_ts = None
    prev_sc = None
    prev_seq = None

    for pk in packets:
        fsi = pk["first_sample_index"]
        sc  = pk["sample_count"]
        ts  = pk["nominal_first_sample_time_s"]
        seq = pk["sequence"]

        expected_ts = fsi / 200.0
        if abs(ts - expected_ts) > 1e-6:
            ts_rule_violations.append({
                "sequence": seq,
                "expected_ts": expected_ts,
                "actual_ts": ts,
                "delta": ts - expected_ts,
            })

        if prev_end is not None:
            if fsi != prev_end:
                index_jumps.append({
                    "from_seq": prev_seq,
                    "to_seq": seq,
                    "expected_fsi": prev_end,
                    "actual_fsi": fsi,
                    "gap_samples": fsi - prev_end,
                })
            expected_next_ts = prev_ts + (prev_sc / 200.0)
            if abs(ts - expected_next_ts) > 1e-6:
                inter_packet_ts_jumps.append({
                    "from_seq": prev_seq,
                    "to_seq": seq,
                    "expected_next_ts": expected_next_ts,
                    "actual_next_ts": ts,
                    "missing_duration_s": round(ts - expected_next_ts, 4),
                    "start_to_start_s": round(ts - prev_ts, 4),
                })

        prev_end = fsi + sc
        prev_ts = ts
        prev_sc = sc
        prev_seq = seq

    return {
        "recording_id": rec["recording_id"],
        "index_jumps": index_jumps,
        "ts_rule_violations": ts_rule_violations,
        "inter_packet_ts_jumps": inter_packet_ts_jumps,
    }


# ─────────────────────────────────────────────────────────────────────────────
#  2. REPRODUCIBLE TIME-DOMAIN EVENT DETECTION
# ─────────────────────────────────────────────────────────────────────────────

def audit_time_domain_events(sig: np.ndarray, fs: float,
                             min_flat_len: int = 3,
                             step_thresh: float = 0.15) -> dict:
    """
    Reproducible detector for flat/stuck sample runs, abrupt step discontinuities,
    and missing data gaps.

    Parameters
    ----------
    sig          : 1-D numpy array of signal values (may contain NaN)
    fs           : Sampling rate in Hz
    min_flat_len : Minimum consecutive identical samples to flag a flat run (default 3)
    step_thresh  : Sample-to-sample difference threshold for step discontinuity (default 0.15 a.u.)
                   Physiological PPG upstroke typically does not exceed 15 a.u./s (0.075 a.u./sample at 200 Hz).
                   A threshold of 0.15 a.u. (30 a.u./s) captures unphysiological step jumps.

    Returns
    -------
    dict with:
        flat_runs: list of dicts {start_idx, end_idx, length, duration_s, value, t_start, t_end}
        abrupt_steps: list of dicts {idx_from, idx_to, t_s, val_from, val_to, jump}
        nan_gaps: list of dicts {start_idx, end_idx, count, t_start, t_end}
    """
    flat_runs = []
    abrupt_steps = []
    nan_gaps = []

    # 1. NaN gaps
    nan_mask = np.isnan(sig)
    if np.any(nan_mask):
        nan_idx = np.where(nan_mask)[0]
        splits = np.where(np.diff(nan_idx) > 1)[0]
        starts = np.insert(nan_idx[splits + 1], 0, nan_idx[0])
        ends = np.append(nan_idx[splits] + 1, nan_idx[-1] + 1)
        for s, e in zip(starts, ends):
            nan_gaps.append({
                "start_idx": int(s),
                "end_idx": int(e),
                "count": int(e - s),
                "t_start": round(s / fs, 3),
                "t_end": round(e / fs, 3),
            })

    # 2. Flat / stuck runs
    diff = np.diff(sig)
    zero_diff = (diff == 0.0)
    in_run = False
    start_idx = 0
    for i, zd in enumerate(zero_diff):
        if zd and not in_run:
            in_run = True
            start_idx = i
        elif not zd and in_run:
            in_run = False
            length = i - start_idx + 1
            if length >= min_flat_len:
                val = float(sig[start_idx])
                flat_runs.append({
                    "start_idx": int(start_idx),
                    "end_idx": int(i + 1),
                    "length": int(length),
                    "duration_s": round(length / fs, 4),
                    "value": round(val, 5),
                    "t_start": round(start_idx / fs, 3),
                    "t_end": round((i + 1) / fs, 3),
                })
    if in_run:
        length = len(diff) - start_idx + 1
        if length >= min_flat_len:
            flat_runs.append({
                "start_idx": int(start_idx),
                "end_idx": int(len(sig)),
                "length": int(length),
                "duration_s": round(length / fs, 4),
                "value": round(float(sig[start_idx]), 5),
                "t_start": round(start_idx / fs, 3),
                "t_end": round(len(sig) / fs, 3),
            })

    # 3. Abrupt steps (ignoring transitions into or out of NaN)
    for i in range(len(sig) - 1):
        if not np.isnan(sig[i]) and not np.isnan(sig[i + 1]):
            jump = sig[i + 1] - sig[i]
            if abs(jump) >= step_thresh:
                abrupt_steps.append({
                    "idx_from": int(i),
                    "idx_to": int(i + 1),
                    "t_s": round(i / fs, 3),
                    "val_from": round(float(sig[i]), 4),
                    "val_to": round(float(sig[i + 1]), 4),
                    "jump": round(float(jump), 4),
                })

    return {
        "flat_runs": flat_runs,
        "abrupt_steps": abrupt_steps,
        "nan_gaps": nan_gaps,
    }


# ─────────────────────────────────────────────────────────────────────────────
#  3. FREQUENCY ANALYSIS
# ─────────────────────────────────────────────────────────────────────────────

def compute_welch(signal: np.ndarray, fs: float, nperseg: int = 512,
                  drop_nan: bool = True) -> tuple:
    """Compute Welch PSD without interpolating NaN gaps."""
    x = signal[~np.isnan(signal)] if drop_nan else signal
    if len(x) < nperseg:
        nperseg = len(x) // 4
    freqs, psd = sp_signal.welch(x, fs=fs, nperseg=nperseg,
                                 window="hann", scaling="density")
    return freqs, psd


def band_power(freqs: np.ndarray, psd: np.ndarray,
               f_low: float, f_high: float) -> float:
    """Integrate PSD over [f_low, f_high] Hz."""
    mask = (freqs >= f_low) & (freqs <= f_high)
    if not mask.any():
        return 0.0
    try:
        trapz_fn = np.trapezoid
    except AttributeError:
        trapz_fn = np.trapz
    return float(trapz_fn(psd[mask], freqs[mask]))


def power_summary(freqs: np.ndarray, psd: np.ndarray) -> dict:
    """
    Return fractional power in physiological and interference bands.
    Labels clarify that 0.5–2.0 Hz contains both pulse fundamental and potential motion.
    """
    total = band_power(freqs, psd, 0, freqs[-1])
    if total == 0:
        return {}
    bands = {
        "dc":                      (0.0,  0.1),
        "fundamental_and_motion":  (0.5,  2.0),
        "pulse":                   (0.5,  5.0),
        "mid":                     (5.0, 30.0),
        "hf":                      (30.0, freqs[-1]),
    }
    return {
        name: {
            "abs_power": band_power(freqs, psd, lo, hi),
            "frac_pct":  100.0 * band_power(freqs, psd, lo, hi) / total,
        }
        for name, (lo, hi) in bands.items()
    }


def compute_spectrogram(signal: np.ndarray, fs: float,
                        nperseg: int = 256, noverlap: int = None):
    """Compute STFT spectrogram, zero-padding NaN gaps with explicit notation."""
    if noverlap is None:
        noverlap = nperseg // 2
    x = np.where(np.isnan(signal), 0.0, signal)
    freqs, t_stft, Sxx = sp_signal.spectrogram(x, fs=fs,
                                                nperseg=nperseg,
                                                noverlap=noverlap,
                                                window="hann",
                                                scaling="density")
    Sxx_db = 10 * np.log10(Sxx + 1e-12)
    return t_stft, freqs, Sxx_db


# ─────────────────────────────────────────────────────────────────────────────
#  4. FILTER DESIGNS (FIR & IIR ALTERNATIVES)
# ─────────────────────────────────────────────────────────────────────────────

def design_bandpass_fir(f_low: float, f_high: float, fs: float,
                        numtaps: int = 201, window: str = "hamming") -> np.ndarray:
    """
    Design a linear-phase Type I FIR bandpass filter using the window method (scipy.signal.firwin).
    NOTE: Windowed FIR filters with Hamming windows are NOT equiripple.
    """
    if numtaps % 2 == 0:
        numtaps += 1
    h = sp_signal.firwin(numtaps,
                         cutoff=[f_low, f_high],
                         pass_zero=False,
                         fs=fs,
                         window=window)
    return h


def design_bandpass_butterworth(f_low: float, f_high: float, fs: float,
                               order: int = 4) -> np.ndarray:
    """
    Design a Butterworth bandpass filter in Second-Order Sections (SOS) format
    for high numerical stability during zero-phase filtering.
    """
    sos = sp_signal.butter(order, [f_low, f_high], btype="bandpass",
                           fs=fs, output="sos")
    return sos


def design_bandpass_remez(f_low: float, f_high: float, fs: float,
                          numtaps: int = 201) -> np.ndarray:
    """
    Design a genuine equiripple FIR bandpass filter using the Parks-McClellan algorithm.
    """
    if numtaps % 2 == 0:
        numtaps += 1
    # Transition bands: 0.2 Hz transition width
    bands = [0.0, max(0.01, f_low - 0.3), f_low, f_high, min(fs/2 - 0.1, f_high + 2.0), fs/2]
    desired = [0, 1, 0]
    h = sp_signal.remez(numtaps, bands, desired, fs=fs)
    return h


def apply_filtfilt(h: np.ndarray, signal: np.ndarray) -> np.ndarray:
    """
    Apply FIR filter forward-and-backward (strict zero-phase).
    Effective magnitude response is squared: |H_eff(f)| = |H(f)|^2.
    NaN gaps are preserved without corrupting adjacent continuous valid blocks.
    """
    nan_mask = np.isnan(signal)
    if not np.any(nan_mask):
        return sp_signal.filtfilt(h, [1.0], signal)

    out = np.full_like(signal, np.nan)
    valid_idx = np.where(~nan_mask)[0]
    if len(valid_idx) == 0:
        return out

    splits = np.where(np.diff(valid_idx) > 1)[0]
    seg_starts = np.insert(valid_idx[splits + 1], 0, valid_idx[0])
    seg_ends = np.append(valid_idx[splits] + 1, valid_idx[-1] + 1)

    min_len = 3 * len(h)
    for s, e in zip(seg_starts, seg_ends):
        if (e - s) >= min_len:
            out[s:e] = sp_signal.filtfilt(h, [1.0], signal[s:e])

    return out


def apply_sosfiltfilt(sos: np.ndarray, signal: np.ndarray) -> np.ndarray:
    """
    Apply SOS IIR filter forward-and-backward (strict zero-phase) safely across NaN gaps.
    """
    nan_mask = np.isnan(signal)
    if not np.any(nan_mask):
        return sp_signal.sosfiltfilt(sos, signal)

    out = np.full_like(signal, np.nan)
    valid_idx = np.where(~nan_mask)[0]
    if len(valid_idx) == 0:
        return out

    splits = np.where(np.diff(valid_idx) > 1)[0]
    seg_starts = np.insert(valid_idx[splits + 1], 0, valid_idx[0])
    seg_ends = np.append(valid_idx[splits] + 1, valid_idx[-1] + 1)

    min_len = 18
    for s, e in zip(seg_starts, seg_ends):
        if (e - s) >= min_len:
            out[s:e] = sp_signal.sosfiltfilt(sos, signal[s:e])

    return out


# ─────────────────────────────────────────────────────────────────────────────
#  5. PEAK DETECTION, TIMING JITTER, AND MORPHOLOGY
# ─────────────────────────────────────────────────────────────────────────────

def detect_peaks(signal: np.ndarray, fs: float,
                 min_hr_bpm: float = 40.0,
                 max_hr_bpm: float = 150.0,
                 prominence_threshold: float = 0.30) -> dict:
    """
    Detect systolic peaks in a PPG signal.
    Inter-beat intervals (IBI) strictly reject intervals bridging across NaN gaps.
    """
    min_dist_samples = int(fs * 60.0 / max_hr_bpm)

    valid = ~np.isnan(signal)
    x = np.where(valid, signal, -np.inf)

    peaks, props = sp_signal.find_peaks(
        x,
        distance=min_dist_samples,
        prominence=prominence_threshold,
    )
    peaks = peaks[valid[peaks]]

    if len(peaks) == 0:
        return {
            "peaks_idx": np.array([], dtype=int),
            "prominences": np.array([]),
            "widths": np.array([]),
            "ptp_amps": np.array([]),
            "ibi_s": np.array([]),
            "hr_mean_bpm": np.nan,
            "hr_std_bpm": np.nan,
        }

    proms, _, _ = sp_signal.peak_prominences(signal, peaks)
    widths_samples, _, _, _ = sp_signal.peak_widths(signal, peaks, rel_height=0.5)

    # Compute true pulse amplitude (peak-to-trough) using local diastolic minima
    ptp_amps = []
    half_cycle = int(0.4 * fs)
    for p in peaks:
        left_bound = max(0, p - half_cycle)
        right_bound = min(len(signal), p + half_cycle)
        left_sub = signal[left_bound:p]
        right_sub = signal[p:right_bound]
        trough = min(
            np.nanmin(left_sub) if len(left_sub) > 0 else signal[p],
            np.nanmin(right_sub) if len(right_sub) > 0 else signal[p]
        )
        ptp_amps.append(signal[p] - trough)

    # IBIs calculated strictly between contiguous beats without any intervening NaNs
    lo, hi = 60.0 / max_hr_bpm, 60.0 / min_hr_bpm
    valid_ibi_list = []
    for p1, p2 in zip(peaks[:-1], peaks[1:]):
        if np.any(np.isnan(signal[p1 : p2 + 1])):
            continue
        dt = float(p2 - p1) / fs
        if lo <= dt <= hi:
            valid_ibi_list.append(dt)

    valid_ibi = np.array(valid_ibi_list, dtype=np.float64)
    hr_mean = 60.0 / np.mean(valid_ibi) if len(valid_ibi) > 0 else np.nan
    hr_std  = (60.0 / np.mean(valid_ibi)**2) * np.std(valid_ibi) if len(valid_ibi) > 1 else 0.0

    return {
        "peaks_idx": peaks,
        "prominences": proms,
        "widths": widths_samples,
        "ptp_amps": np.array(ptp_amps),
        "ibi_s": valid_ibi,
        "hr_mean_bpm": float(hr_mean),
        "hr_std_bpm": float(hr_std),
    }


def match_peaks_with_audit(res_raw: dict, res_filt: dict,
                           t: np.ndarray, tol_s: float = 0.05) -> dict:
    """
    Rigorously match detected raw peaks to filtered peaks within a fixed tolerance window.
    Separately accounts for:
    - Matched pairs
    - Unmatched raw peaks (noise false alarms)
    - Unmatched filtered peaks (missed cardiac beats)
    - Full distribution of timing shifts (mean, std, median, min, max, max absolute shift)
    """
    t_raw = t[res_raw["peaks_idx"]]
    t_filt = t[res_filt["peaks_idx"]]

    matched = []
    unmatched_raw = set(range(len(t_raw)))
    unmatched_filt = []

    for i_f, tf in enumerate(t_filt):
        if len(t_raw) == 0:
            unmatched_filt.append(i_f)
            continue
        diffs = np.abs(t_raw - tf)
        best_r = int(np.argmin(diffs))
        if diffs[best_r] <= tol_s:
            dt_ms = (tf - t_raw[best_r]) * 1000.0
            matched.append({
                "pulse_num": len(matched) + 1,
                "filt_idx": int(res_filt["peaks_idx"][i_f]),
                "raw_idx": int(res_raw["peaks_idx"][best_r]),
                "t_filt_s": round(float(tf), 4),
                "t_raw_s": round(float(t_raw[best_r]), 4),
                "dt_ms": round(float(dt_ms), 2),
                "amp_raw": round(float(res_raw["peaks_idx"][best_r]), 4),
                "val_raw": round(float(res_raw["prominences"][best_r]), 4),
                "raw_ptp": round(float(res_raw["ptp_amps"][best_r]), 4),
                "filt_ptp": round(float(res_filt["ptp_amps"][i_f]), 4),
                "width_raw_ms": round(float(res_raw["widths"][best_r] / 200.0 * 1000.0), 1),
                "width_filt_ms": round(float(res_filt["widths"][i_f] / 200.0 * 1000.0), 1),
            })
            unmatched_raw.discard(best_r)
        else:
            unmatched_filt.append(i_f)

    dt_values = [m["dt_ms"] for m in matched]

    timing_stats = {
        "n_matched": len(matched),
        "n_unmatched_raw": len(unmatched_raw),
        "n_unmatched_filt": len(unmatched_filt),
        "mean_dt_ms": float(np.mean(dt_values)) if dt_values else 0.0,
        "std_dt_ms": float(np.std(dt_values)) if dt_values else 0.0,
        "median_dt_ms": float(np.median(dt_values)) if dt_values else 0.0,
        "min_dt_ms": float(np.min(dt_values)) if dt_values else 0.0,
        "max_dt_ms": float(np.max(dt_values)) if dt_values else 0.0,
        "max_abs_dt_ms": float(np.max(np.abs(dt_values))) if dt_values else 0.0,
    }

    return {
        "matched": matched,
        "unmatched_raw_indices": list(unmatched_raw),
        "unmatched_filt_indices": unmatched_filt,
        "timing_stats": timing_stats,
    }


def morphology_table(signal: np.ndarray, t: np.ndarray,
                     peak_result: dict, fs: float) -> list:
    """Compute per-pulse morphological descriptors for detected peaks."""
    rows = []
    for i, idx in enumerate(peak_result["peaks_idx"]):
        rows.append({
            "peak_time_s":    float(t[idx]),
            "peak_value":     float(signal[idx]),
            "peak_amplitude": float(signal[idx]),
            "prominence":     float(peak_result["prominences"][i]),
            "ptp_amplitude":  float(peak_result["ptp_amps"][i]),
            "width_samples":  float(peak_result["widths"][i]),
            "width_s":        float(peak_result["widths"][i] / fs),
        })
    return rows
