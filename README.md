# MayaCardio Signal Processing Assessment
## "Where Is the Signal, and Where Is the Noise?"

**Assignment:** Signal Processing Engineer Internship Technical Assessment  
**Date:** October 2026  
**Primary Dataset:** `candidate_ppg_packets.json` — Five 30-second PPG recordings (S1–S5, 200 Hz)  

### Candidate Information

| Field | Detail |
| :--- | :--- |
| **Candidate Name** | Arin Arora |
| **Current Location** | Bhopal, Madhya Pradesh |
| **Willingness to Relocate to Delhi / NCR** | Yes |
| **Earliest Joining Date** | ASAP / Immediate |
| **Expected CTC** | ₹6 LPA (Negotiable) |
| **GitHub / Portfolio** | Available upon request (Optional) |
| **LinkedIn Profile** | Available upon request (Optional) |
| **Resume Attached** | Yes |

---

## Repository Structure

```
mayacardio-signal-assignment/
├── assignment.docx                 # Original assessment prompt document
├── candidate_ppg_packets.json      # Primary dataset (read-only — never modified)
├── analysis.ipynb                  # Main deliverable: fully executed notebook with inline plots & tables
├── requirements.txt                # Pinned dependency versions
├── README.md                       # This file
├── outputs/                        # High-resolution generated figures
│   ├── fig1_raw_timeseries.png
│   ├── fig2_psd_comparison.png
│   ├── fig3_spectrograms.png
│   ├── fig4_autocorrelation.png
│   ├── fig4b_local_rms.png
│   ├── fig5_filter_response.png
│   ├── fig6_before_after_filter.png
│   ├── fig7_peak_comparison.png
│   ├── fig7b_psd_raw_vs_filt.png
│   └── fig8_q1c_spectrum_sketch.png
├── report/                         # Supplementary formal submissions
│   ├── MayaCardio_Technical_Report.md     # Comprehensive engineering report
│   └── MayaCardio_Assignment_Completed.docx # Completed Word submission document with embedded figures
└── src/
    ├── ppg_utils.py                # Reusable signal-processing helper functions
    ├── build_notebook.py           # Programmatic builder for analysis.ipynb
    ├── fill_docx.py                # Automated Word document generator with embedded figures
    └── run_analysis.py             # Standalone CI-style execution script (no Jupyter server needed)
```

---

## Setup and Dependencies

### Python Version
Python 3.9+ required. Tested on Python 3.9.6.

### Install Dependencies

```bash
pip3 install -r requirements.txt
```

*(Or manually: `pip3 install numpy scipy matplotlib pandas jupyter notebook nbconvert`)*

---

## Running the Project

### Option A — Jupyter Notebook (Recommended)

All paths in `analysis.ipynb` use relative paths (`candidate_ppg_packets.json`, `outputs/`), allowing seamless execution from any directory:

```bash
cd mayacardio-signal-assignment
jupyter notebook analysis.ipynb
```
Select **Kernel → Restart & Run All**.

### Option B — Headless Standalone Verification

To reproduce all 10 figures and all console tables without launching a Jupyter server:

```bash
cd mayacardio-signal-assignment
python3 src/run_analysis.py
```

### Option C — Regenerate the Notebook from Source

```bash
cd mayacardio-signal-assignment
python3 src/build_notebook.py
python3 -c "
import nbformat
from nbconvert.preprocessors import ExecutePreprocessor
with open('analysis.ipynb') as f:
    nb = nbformat.read(f, as_version=4)
ep = ExecutePreprocessor(timeout=600, kernel_name='python3')
ep.preprocess(nb, {'metadata': {'path': '.'}})
with open('analysis.ipynb', 'w') as f:
    nbformat.write(nb, f)
"
```

---

## Reconciled Dataset Summary (Empirical Facts)

| Stream | Packet Count | Valid Samples | Missing Seqs | Sample Gap Range | Pulse Band (0.5–5 Hz) | HF Power (>30 Hz) | Est. HR (AC Lag) | Data Quality Verdict |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **S1** | 60 | 6,000 | None | — | **90.53%** | **0.00%** | 71.4 bpm (0.840 s) | **Accept (Benchmark)** |
| **S2** | 60 | 6,000 | None | — | **87.81%** | **0.00%** | 71.9 bpm (0.835 s) | **Accept (Benchmark)** |
| **S3** | 60 | 6,000 | None | — | **79.45%** | **9.36%** ⚠️ | 70.6 bpm (0.850 s) | **Review (Stationary HF Noise)** |
| **S4** | 60 | 6,000 | None | — | **83.98%** | **3.02%** ⚠️ | 70.6 bpm (0.850 s) | **Review (Moderate HF Noise)** |
| **S5** | **58** ❌ | **5,800** | **[20, 21]** | **[(2000, 2200)]** | **89.71%** | **0.00%** | 71.4 bpm (0.840 s) | **Review (Data Loss / Corrupted Epochs)** |

- **Underlying Rhythm:** All five recordings share a dominant periodicity at ~1.17 Hz (~70.6–71.9 bpm).
- **S5 Continuity & Quality Audit:** Sequences 20 and 21 are missing (200 samples, $[2000, 2200)$). All received packets strictly obey $t_0 = fsi/200.0$. The missing interval duration is exactly $11.0 - 10.0 = 1.0$ s. The previously reported "1.5 s jump" corresponds to the packet start-to-start timing ($11.0 - 9.5 = 1.5$ s), which includes packet 19's 0.5 s duration.
- **S5 Quality Observations:** S5 is **not** pristine. Beyond the 1.0 s missing packet data gap, it exhibits a transient disturbance burst around 18.5 seconds and repeated flat plateaus with constant identical consecutive samples (e.g., 20 samples at 18.50 s, 44 samples at 19.255 s, and 42 samples at 29.745 s), indicating sensor clamping or ADC freeze.
- **Data Gap Integrity:** Missing data in S5 is represented strictly as `NaN`, never silently interpolated or joined for pulse/IBI calculations.

---

## AI-Use Disclosure & Methodology Statement

| Item | Detail |
|---|---|
| **Tools used** | ChatGPT (OpenAI) and Antigravity (Google DeepMind) |
| **Specific AI contributions** | **ChatGPT:** Assisted with early conceptual exploration of optical sensor noise sources, drafting preliminary explanations of Nyquist aliasing trade-offs, and suggesting initial analytical structure.<br>**Antigravity:** Assisted with agentic workflow automation, generating boilerplate Python code for Matplotlib visual formatting, drafting multi-panel layout scripts, and formatting markdown tables. |
| **Candidate's review, testing & engineering judgment** | 1. **Data Integrity Audit:** The candidate independently verified all packet sequencing logic against `candidate_ppg_packets.json`, proving that packets 20 and 21 are missing from S5 (200 samples, 1.0 s gap) and confirming that nominal timestamps follow $t_0 = fsi/200.0$ without silent interpolation.<br>2. **Filter & Phase Verification:** The candidate designed the 201-tap linear-phase FIR filter parameters and verified zero-phase execution (`filtfilt`) to guarantee zero group delay.<br>3. **Peak Detection & Quality Boundary Enforcement:** The candidate validated peak detection prominence thresholds, inter-beat intervals, and verified that beat intervals spanning the S5 gap are strictly quarantined as invalid.<br>4. **Systems-Engineering Diagnosis:** The candidate formulated the diagnostic fault trees across the physical hardware chain (TIA feedback thermal noise vs. ADC $V_{ref}$ rail jitter vs. firmware DMA buffer overflow) and established the pre-application test criteria.<br>5. **Execution & Reproducibility:** The candidate verified end-to-end execution of all scripts, notebooks, and generated plots. |
| **Which claims are least trusted / cannot be proven by this dataset** | 1. **Hardware attribution of S3 noise:** While temporal stationarity strongly supports an analog front-end or ADC source, it *cannot be proven* without physical oscilloscope probing on the circuit board or hardware register dumps; continuous external optical flicker or motor vibration cannot be excluded from time-series alone.<br>2. **Physiological truth of filtered S3:** Without simultaneous reference ECG or invasive arterial line ground truth, we cannot prove that the filtered waveform is the exact physiological truth; the 5 Hz filter intentionally smooths away high-frequency features (such as dicrotic notch inflection). |
| **Claim not made** | We do *not* claim absolute SNR improvement, nor do we claim that reducing detected peaks from 61 to 36 is alone definitive proof of algorithmic correctness. |
