# Strict Pre-Submission Audit Report: `mayacardio-signal-assignment-v2`

A strict line-by-line audit was performed comparing the original [`assignment.docx`](file:///Users/arinarora/Desktop/MayaCardio/mayacardio-signal-assignment-v2/assignment.docx) against [`MayaCardio_Assignment_Completed.docx`](file:///Users/arinarora/Desktop/MayaCardio/mayacardio-signal-assignment-v2/report/MayaCardio_Assignment_Completed.docx), [`MayaCardio_Technical_Report.md`](file:///Users/arinarora/Desktop/MayaCardio/mayacardio-signal-assignment-v2/report/MayaCardio_Technical_Report.md), and [`analysis.ipynb`](file:///Users/arinarora/Desktop/MayaCardio/mayacardio-signal-assignment-v2/analysis.ipynb).

---

## 1. Direct Alignment Matrix Against `assignment.docx`

| Prompt Section & Actual Assignment Requirement | Deliverable Response Location | Strict Audit Finding |
| :--- | :--- | :--- |
| **Q1A. Observe & Form Hypotheses:**<br>• Plot all five unmodified 30 s streams.<br>• Pick two meaningfully different recordings.<br>• Multi-domain description (time, frequency, etc.).<br>• Two competing explanations, distinguishing prediction, and smallest test to change mind.<br>• Downstream impacts (pulse counting, peak timing, pulse area, morphology).<br>• Provisional Accept / Review / Reject verdicts.<br>• One unusual observation with two explanations and a simple distinguishing check. | • **Completed DOCX:** §Case 1, Response to Q1A (p. 53–70)<br>• **Markdown Report:** §Case 1 -> Q1A (Subsections 1–7)<br>• **Notebook:** Cells 2–6<br>• **Figures:** `fig1_raw_timeseries.png`, `fig2_psd_comparison.png`, `fig3_spectrograms.png`, `fig4_autocorrelation.png`, `fig4b_local_rms.png` | **Full Match.**<br>• Competing hypotheses for S3 noise: Electronic front-end / ADC vs. physical tremor. Distinguishing prediction: stationarity. Falsification test: rolling RMS & STFT stationarity.<br>• Unusual observation: S5 dropped packets 20–21 (1.0 s gap). Explanations: firmware DMA starvation vs. wireless transport packet drop. Distinguishing check: internal MCU `dma_overflow_counter` vs. gateway sequence logs. |
| **Q1B. Choose, Test & Challenge One Mitigation:**<br>• Select one recording with visible disturbance but recognizable pulses.<br>• Pre-application specifications (expected changes, invariants, failure criteria).<br>• Implement method, plot same interval before & after.<br>• Programmatic comparison of peak timing, height, width, and morphology.<br>• Explain what cannot be reliably measured.<br>• Did method improve measurement, verification method, ground truth limitations. | • **Completed DOCX:** §Case 1, Response to Q1B (p. 70–83)<br>• **Markdown Report:** §Case 1 -> Q1B (Subsections 1–6)<br>• **Notebook:** Cells 7–10<br>• **Figures:** `fig5_filter_response.png`, `fig6_before_after_filter.png`, `fig7_peak_comparison.png`, `fig7b_psd_raw_vs_filt.png` | **Full Match.**<br>• Selected S3, designed 201-tap linear-phase FIR (0.5–5.0 Hz, zero-phase `filtfilt`).<br>• 36 matched pulses evaluated: mean timing shift $+7.08$ ms (passes $\le 10$ ms avg criterion), max $| \Delta t | = 45.0$ ms (fails individual $<20$ ms criterion), amplitude attenuation $-48.65\%$ (fails $<20\%$ retention criterion), width $+5.54$ ms.<br>• Crucial critique: reduction in peak count (61 $\rightarrow$ 36) alone is not proof of improvement; corroborated by autocorrelation (70.6 bpm, 0.850 s lag) and regular IBI ($0.838 \pm 0.020$ s). |
| **Q1C. Spectrum & Sampling Thought Experiment:**<br>• Signal with useful content up to 30 Hz.<br>• Periodic disturbance at 10 Hz.<br>• Motion components between 0.5–2.0 Hz.<br>• Sampled at 200 Hz with **NO analog prefilter**.<br>• Annotated spectrum sketch (0–100 Hz).<br>• Overlapping components, filter trade-offs (damage to pulse upstroke / fundamental).<br>• What must be prevented/measured earlier in the acquisition chain.<br>• Filter prioritization ranking. | • **Completed DOCX:** §Case 1, Response to Q1C (p. 84–89)<br>• **Markdown Report:** §Case 1 -> Q1C<br>• **Notebook:** Cell 11<br>• **Figure:** `fig8_q1c_spectrum_sketch.png` | **Full Match.**<br>• Sketches in-band harmonics (10, 20, 30 Hz) and 0.5–2.0 Hz motion overlapping cardiac fundamental.<br>• Explicitly details absence of analog anti-aliasing prefilter: out-of-band energy ($>100$ Hz) folds back irreversibly into $0\text{--}100$ Hz ($f_{\text{alias}} = \|f - k \cdot 200\|$).<br>• Priority 1: Hardware analog anti-aliasing prefilter; Priority 2: Firmware narrow adaptive notch at 10 Hz; Priority 3: Co-located 3-axis accelerometer with multi-channel adaptive cancellation (NLMS). |
| **Case 2. Trace Fault Through Whole System:**<br>• Choose TWO suspicious observations.<br>• (a) Two plausible fault locations at different stages.<br>• (b) Evidence to request to distinguish them.<br>• (c) Hardware/firmware prevention action AND software-level safe-failure rule.<br>• (d) Verification test.<br>• Prioritize the FIRST THREE checks.<br>• 3–5 sentence engineering team recommendation. | • **Completed DOCX:** §Case 2 (p. 90–94)<br>• **Markdown Report:** §Case 2<br>• **Notebook:** Cell 12 | **Full Match.**<br>• Observation 1 (S3 broadband HF noise): Stage 2 (TIA) vs Stage 4 (ADC V_ref). Evidence: Oscilloscope probing. Mitigation: RC pole at ADC pin + `FLAG_EXCESSIVE_HF_NOISE`. Test: Optical phantom calibrator.<br>• Observation 2 (S5 missing packets 20–21): Stage 5 (DMA buffer) vs Stage 6 (BLE packet drop). Evidence: MCU drop counter vs BLE log. Mitigation: Double-buffering + explicit NaN masking (`FLAG_DATA_GAP_ACTIVE`). Test: 8-hr communication stress test.<br>• Priority First Three Checks & 4-sentence team recommendation included. |
| **Case 3 / Section 4. Judgment Situations:**<br>• Situation A: Request to hide low-quality flag before demo (2–3 sentences).<br>• Situation B: Mentor points out filter comparison excluded difficult samples (2–3 sentences). | • **Completed DOCX:** §Case 3 (p. 95–98)<br>• **Markdown Report:** §Case 3<br>• **Notebook:** Cell 13 | **Full Match.**<br>• Situation A: Refuse to hide flag; transparent quality indicator demonstrates clinical maturity and patient safety.<br>• Situation B: Write regression across entire dataset including gap and noise epochs; withdraw universal claim and document operational envelope if mentor is correct. |
| **Section 5. AI-Use Disclosure & Candidate Info:**<br>• Identify tools used, where they helped, what was checked independently, claims least trusted.<br>• Candidate details table. | • **Completed DOCX:** Candidate Table (p. 1) & §Section 5 (p. 99–101)<br>• **Markdown Report:** Candidate Table & §3 AI Disclosure<br>• **Notebook:** Cell 14<br>• **README:** AI Disclosure Table | **Full Match.**<br>• Discloses **ChatGPT (OpenAI)** and **Antigravity (Google DeepMind)**.<br>• Personal candidate fields remain blank underlines (`____________________`). No details were fabricated. |

---

## 2. Specific Verification of Technical Phenomena

1. **Unmatched Peaks in S3 (61 Raw vs. 36 Filtered):**
   - In raw S3, spurious derivative inflections caused by high-frequency noise spikes triggered 61 detections ($HR = 120.6 \pm 36.8$ bpm).
   - Zero-phase filtering removed noise triggers, leaving 36 genuine beats ($HR = 71.6 \pm 1.7$ bpm, $IBI = 0.838 \pm 0.020$ s).
   - The analysis explicitly states: *A reduction in peak count alone does not prove algorithmic improvement; it is substantiated here because the filtered rate matches the independent autocorrelation fundamental (70.6 bpm, 0.850 s lag).*

2. **Amplitude Loss ($-48.65\%$ Average):**
   - The $-48.65\%$ attenuation exceeds the pre-application $<20\%$ retention criterion.
   - The cause is documented: raw peaks were riding on additive noise crests and a DC baseline pedestal ($\approx 102.5$ mV). The bandpass filter removed the DC pedestal and high-frequency noise crests, leaving zero-centered AC pulsatile amplitude.

3. **Timing Deviations ($+7.08$ ms Mean, $45.0$ ms Max):**
   - The mean shift of $+7.08$ ms satisfies the $\le 10$ ms average criterion due to zero group delay in bidirectional filtering (`filtfilt`).
   - The maximum individual shift reached $45.0$ ms (at pulse #30), failing the $<20$ ms individual criterion. This occurs because local noise spikes shift raw local extrema away from the true physiological peak summit.

4. **S5 NaN Data Gap (Samples 2000–2199, Exactly 1.000 s):**
   - Exactly two 100-sample packets (sequences 20 and 21) are missing.
   - Timestamps obey $t_0 = fsi/200.0$ ($t_{19} = 9.50$ s, duration $0.5$ s; $t_{22} = 11.00$ s).
   - The missing span is represented as `np.nan` (never interpolated or joined), preventing false beat detections or corrupted inter-beat intervals.

---

## 3. Scope & Repository Integrity

- **Original V1 Folder:** `mayacardio-signal-assignment/` was **not modified**.
- **Raw Dataset:** `candidate_ppg_packets.json` has identical sha256 checksums across V1 and V2:
  `6f239016641f47153a48cde6a053fd92634fbd6491523bd63001ea7bb4793319`.
- **Notebook Execution:** [`analysis.ipynb`](file:///Users/arinarora/Desktop/MayaCardio/mayacardio-signal-assignment-v2/analysis.ipynb) was executed in place via `nbconvert`. All 10 code cells completed with `errors = 0`.
- **Word Document:** [`MayaCardio_Assignment_Completed.docx`](file:///Users/arinarora/Desktop/MayaCardio/mayacardio-signal-assignment-v2/report/MayaCardio_Assignment_Completed.docx) was generated directly from `assignment.docx`, retaining all prompt text and embedding all 10 high-resolution figures.

---

## 4. Final Submission ZIP Verification

- **Archive File:** `/Users/arinarora/Desktop/MayaCardio/mayacardio_signal_processing_submission_v2.zip`
- **File Size:** `8.3 MB (8,655,872 bytes)`
- **Integrity Test (`unzip -t`):** **`No errors detected in compressed data.`**

### Verified Archive Contents
```text
mayacardio-signal-assignment-v2/
├── README.md
├── analysis.ipynb
├── assignment.docx
├── candidate_ppg_packets.json
├── requirements.txt
├── report/
│   ├── MayaCardio_Assignment_Completed.docx
│   └── MayaCardio_Technical_Report.md
├── src/
│   ├── build_notebook.py
│   ├── fill_docx.py
│   ├── ppg_utils.py
│   └── run_analysis.py
└── outputs/
    ├── fig1_raw_timeseries.png
    ├── fig2_psd_comparison.png
    ├── fig3_spectrograms.png
    ├── fig4_autocorrelation.png
    ├── fig4b_local_rms.png
    ├── fig5_filter_response.png
    ├── fig6_before_after_filter.png
    ├── fig7_peak_comparison.png
    ├── fig7b_psd_raw_vs_filt.png
    └── fig8_q1c_spectrum_sketch.png
```

---

## 5. Audit Conclusion

All required questions, figures, tables, mathematical formulations, and engineering evaluations are complete, accurate, and consistent across deliverables. No tasks remain incomplete.