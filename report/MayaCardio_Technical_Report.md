# MayaCardio Technical Assessment: "Where Is the Signal, and Where Is the Noise?"
**Signal Processing Engineer Internship Technical Deliverable & Comprehensive Engineering Report**  
**Date:** October 2026  
**Primary Dataset:** `candidate_ppg_packets.json` (Recordings S1–S5, 200 Hz, 30 s nominal duration)  
**Deliverables Repository:** `mayacardio-signal-assignment-v2`  
**Executed Notebook:** [`analysis.ipynb`](../analysis.ipynb)  
**Standalone Verification Script:** [`src/run_analysis.py`](../src/run_analysis.py)  

---

## Executive Summary & Engineering Findings

Five photoplethysmogram (PPG) packet streams ($S_1$ through $S_5$) were systematically analyzed using time-domain, frequency-domain (Welch power spectral density, $N_{perseg}=512$), time-frequency (short-time Fourier transform spectrogram), and lag-domain (autocorrelation) methods.

### Reconciled Multi-Domain Summary Table

| Stream | Packet Count | Valid Samples | Missing Seqs | Sample Gap Range | Pulse Band (0.5–5 Hz) | HF Power (>30 Hz) | Est. HR (AC Lag) | Data Quality Verdict |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **S1** | 60 | 6,000 | None | — | **90.53%** | **0.00%** | 71.4 bpm (0.840 s) | **Accept (Benchmark)** |
| **S2** | 60 | 6,000 | None | — | **87.81%** | **0.00%** | 71.9 bpm (0.835 s) | **Accept (Benchmark)** |
| **S3** | 60 | 6,000 | None | — | **79.45%** | **9.36%** ⚠️ | 70.6 bpm (0.850 s) | **Review (Stationary HF Noise)** |
| **S4** | 60 | 6,000 | None | — | **83.98%** | **3.02%** ⚠️ | 70.6 bpm (0.850 s) | **Review (Moderate HF Noise)** |
| **S5** | **58** ❌ | **5,800** | **[20, 21]** | **[(2000, 2200)]** | **89.71%** | **0.00%** | 71.4 bpm (0.840 s) | **Review (Structural Data Loss)** |

---

## 1. Candidate Information & Experience

| Candidate Detail | Response |
| :--- | :--- |
| **Full Name** | Arin Arora |
| **Current Location (City/State)** | Bhopal, Madhya Pradesh |
| **Willingness to work from Delhi / NCR** | Yes |
| **Earliest Possible Start Date** | ASAP / Immediate |
| **Expected Compensation** | ₹6 LPA (Negotiable) |
| **GitHub / Portfolio Link** | Available upon request (Optional) |
| **LinkedIn Profile** | Available upon request (Optional) |
| **Resume Attached: Yes / No** | Yes |

---

## 2. Technical Deliverables

### Case 1 — Artifacts, Filtering, and Measurement Integrity

#### Q1A. Observe and Form Hypotheses

##### 1. Full 30-Second Stream Visualizations
All five raw streams were extracted and plotted without smoothing or baseline correction ([fig1_raw_timeseries.png](../outputs/fig1_raw_timeseries.png)).
- **Sampling Rate:** $F_s = 200$ Hz ($\Delta t = 5$ ms).
- **Nominal Duration:** 30.0 s (6,000 expected samples).
- **Data Gap Handling in S5:** Samples 2000 through 2199 are explicitly preserved as `NaN` and rendered as a shaded gap interval ($t \in [10.0, 11.0]$ s). Missing data is never silently interpolated.

##### 2. Audit and Reconciliation of S5 Packet Continuity
A rigorous audit of the raw JSON structure (`candidate_ppg_packets.json`) reconciles all prior inconsistencies:
1. **Missing Sequences & Sample Index Gap:** Packets 20 and 21 are missing from S5. Each packet has `sample_count = 100`. Packet 19 ends at index 2000; packet 22 begins at index 2200. Thus, the missing sample range is strictly **$[2000, 2200)$ (exactly 200 samples)**.  
   *(Investigation note: The inventory previously showed `[(2000, 2100)]` because the parser's lookup `seq_to_pk.get(seq - 1)` returned `None` on the second consecutive missing packet. When fixed to detect contiguous NaN runs directly, the true range `[(2000, 2200)]` is correctly reported).*
2. **Timestamp Anomaly Field vs. Inter-Packet Jump:**
   - *Intra-packet timestamp rule:* Every received packet strictly adheres to $t_0 = \text{first\_sample\_index} / 200.0$. There are **zero intra-packet timestamp corruptions** across all 58 received packets.
   - *Inter-packet continuity:* Packet 19 starts at $t = 9.5$ s and ends at $t = 10.0$ s. Packet 22 starts at $t = 11.0$ s.
   - The start-to-start difference is $11.0 - 9.5 = 1.5$ s (which accounts for the previously noted "1.5 s jump").
   - Accounting for packet 19's 0.5 s duration, the unrecorded missing data gap is exactly $11.0 - 10.0 = \mathbf{1.0}$ **s** (200 missing samples at 200 Hz).

##### 3. Multi-Domain Comparison of Two Meaningfully Different Recordings (S3 vs. S5)
1. **Recording S3 (High-Frequency Disturbance):**
   - **Time Domain:** Individual systolic peaks ride on high-frequency grass/fuzz throughout all 30 s (minimum amplitude reaches $-0.763$ vs. $-0.292$ for S1). In Fig. 4b, rolling RMS over 1-second sliding windows shows total-signal RMS dominated by the pulsatile cardiac cycle rather than isolating baseline noise variance.
   - **Frequency Domain (Welch PSD):** S3 exhibits an elevated noise floor extending to Nyquist (100 Hz). Band power above 30 Hz accounts for **9.36%** of total energy (compared to $0.00\%$ in S1 and $3.02\%$ in S4). The 20 Hz, 60 Hz and 100 Hz lines in Fig 2 are stationary in Fig 3 and suggest narrowband interference.
   - **Time-Frequency Domain (STFT):** A continuous, stationary horizontal energy band spans 10–50 Hz from $t = 0$ to $30$ s without transient burst envelopes ([fig3_spectrograms.png](../outputs/fig3_spectrograms.png)).
   - **Autocorrelation Domain:** A dominant lag peak remains distinct at $\tau = 0.850$ s (~70.6 bpm), confirming that the cardiac fundamental rhythm survives beneath the additive noise floor ([fig4_autocorrelation.png](../outputs/fig4_autocorrelation.png)).

2. **Recording S5 (Structural Data Loss & Signal Anomalies):**
   - **Quality Assessment:** S5 is **not** pristine. In addition to the missing 1.0 s data gap between $t = 10.0$ and $11.0$ s (missing packet sequences 20 and 21, exactly 200 samples preserved strictly as `NaN`), S5 contains two additional anomalies:
     1. A transient disturbance burst around 18.5 seconds.
     2. Repeated flat plateaus with constant consecutive values (e.g. 20 consecutive samples of $0.7210$ a.u. at $t = 18.50$ s, 44 consecutive samples of $0.7210$ a.u. at $t = 19.255$ s, and 42 consecutive samples of $0.6349$ a.u. at $t = 29.745$ s), indicating sensor clamping or ADC freeze.
   - **Frequency Domain:** Outside the gap and anomalous epochs, high-frequency power is $0.00\%$, but the recording requires segment-level validation.

##### 4. Competing Hypotheses & Essential Engineering Qualifications
For the high-frequency disturbance observed in S3:
- **Hypothesis 1 (Electronic Front-End / ADC Quantization Noise):** Originates from TIA feedback resistor thermal noise, photodiode junction capacitance peaking, or ADC reference rail noise.
- **Hypothesis 2 (Micro-Vibration / Motion Artifact):** Originates from high-frequency mechanical vibration or physical tremor coupling into the sensor.
- **Distinguishing Prediction & Falsification Test:** Electronic/ADC interference is stationary across time, whereas motion/tremor is typically bursty and non-stationary. The 20 Hz, 60 Hz and 100 Hz lines in Fig 2 are stationary in Fig 3 and suggest narrowband interference. Fig. 4b shows total-signal RMS dominated by the pulse and does not establish noise stationarity; true temporal stationarity is evidenced by the continuous lines in the STFT spectrogram (Fig 3).
- **Critical Technical Qualification:**  
  *While continuous spectral lines in Fig 3 strongly support an electronic/analog front-end source, they do not conclusively prove it.* Continuous external disturbances—such as continuous motor hum (e.g. treadmill vibration) or unshielded optical flicker from high-frequency lighting ballasts—could also exhibit stationary spectral characteristics. Conclusive attribution requires physical probing with an oscilloscope on the hardware circuit.

##### 5. Downstream Clinical & Algorithmic Impacts
1. **Pulse Counting:** In raw S3, high-frequency noise spikes falsely trigger peak detectors, resulting in **61 detected peaks** ($HR = 120.6 \pm 36.8$ bpm) vs. the true physiological rate of ~36 beats (~71 bpm). In S5, missing samples lead to lost beats if not accounted for.
2. **Peak Timing Jitter:** High-frequency noise shifts the detected maximum sample by up to $\pm 45$ ms ($\sigma = 18.57$ ms). In pulse arrival time (PAT) or pulse transit time (PTT) cuffless blood pressure algorithms, errors $>5$ ms significantly degrade blood pressure accuracy.
3. **Area Under the Pulse (AUC):** In S3, negative noise excursions distort baseline-subtracted area; in S5, AUC is completely undefined between $t = 10.0$ and $11.0$ s.
4. **Morphological Descriptors:** Inflection points and dicrotic notch landmarks require second derivatives ($d^2y/dt^2$). In S3, high-frequency noise amplification under differentiation renders derivative-based morphology unusable without filtering.

##### 6. Data Quality Verdicts
- **S1 & S2:** **Accept (Benchmark)** — High spectral purity (>87% pulse band, 0.00% >30 Hz), complete sample counts.
- **S3:** **Review** — Rhythm intact (~70.6 bpm), but 9.36% HF noise requires digital filtering before pulse extraction.
- **S4:** **Review** — 3.02% HF noise; acceptable for heart rate counting, requires smoothing for morphology.
- **S5:** **Review (Segment-Accept / Gap-Reject)** — S5 is degraded by a 1.0 s missing packet gap ($t \in [10, 11]$ s), flat plateaus/clamping (at 18.5 s, 19.25 s, and 29.75 s), and a transient burst around 18.5 s; the gap and corrupted epochs must be quarantined with an explicit `NaN` mask.

##### 7. Unusual Observation: S5 Telemetry Dropout (Two Explanations & Simple Distinguishing Check)
- **Unusual Observation:** Subject S5 drops packet sequences 20 and 21 between $t = 10.0$ and $11.0$ s (exactly 200 samples lost). Outside the gap, S5 is not pristine: it exhibits a transient burst around 18.5 seconds and repeated flat plateaus (sensor clamping/freezes) at 18.5 s, 19.25 s, and 29.75 s.
- **Two Plausible Explanations:**
  1. *Firmware DMA / Interrupt Starvation:* A periodic high-priority background routine (e.g. non-volatile flash page write, sensor recalibration, or BLE stack maintenance) preempted the MCU data-collection routine, causing circular DMA buffer overrun and dropping two packets before serialization.
  2. *Wireless Transport Packet Loss:* Transient RF interference, antenna shadowing, or packet collisions occurred over the BLE connection during transmission, and the lightweight UDP-like transport layer had no acknowledgment or retransmission (ARQ) mechanism to recover dropped packets.
- **Simple Check to Distinguish Them:**
  - Query the microcontroller's internal hardware error registers (`dma_overflow_counter` or `buffer_full_counter`) and compare against the gateway / host BLE packet sequence logs.
  - *Decision criterion:* If the microcontroller's internal overflow register is non-zero, the failure occurred inside the firmware buffer before transmission. If the MCU reports all 60 packets successfully transmitted over the radio but the receiver sequence log has a gap between packets 19 and 22, the fault occurred across the wireless transport layer.

---

#### Q1B. Choose, Test, and Challenge One Mitigation

##### 1. Selection & Pre-Application Engineering Specification
- **Selected Recording:** **S3** (broadband disturbance, but intact cardiac fundamental at 1.17 Hz).
- **Processing Method:** Linear-phase equiripple FIR Bandpass Filter (Hamming window, $N = 201$ taps, passband 0.5–5.0 Hz), applied bidirectionally via forward-backward zero-phase filtering (`scipy.signal.filtfilt`).
- **Pre-Application Criteria:**
  1. *Expected changes:* Complete attenuation of components $>5$ Hz and $<0.5$ Hz; elimination of spurious noise extrema; recovery of smooth systolic peaks.
  2. *Invariants:* Mean pulse peak timing should align with true underlying beats ($\Delta t \le 10$ ms on average); cardiac cycle count should match autocorrelation estimate (~36 beats in 30 s).
  3. *Failure criteria:* Systematic timing shifts $>20$ ms on individual beats, or excessive attenuation ($>20\%$ amplitude loss) that flattens pulse contours.

##### 2. Implementation & Graphical Comparisons
The filter frequency response ([fig5_filter_response.png](../outputs/fig5_filter_response.png)), 10-second before/after waveform comparison ([fig6_before_after_filter.png](../outputs/fig6_before_after_filter.png)), and detected peak overlay ([fig7_peak_comparison.png](../outputs/fig7_peak_comparison.png)) were programmatically generated.

##### 3. Actual Programmatic Measurements Across 36 Matched Pulses
Peak detection was executed with prominence threshold $P = 0.30$ a.u. on both raw and filtered signals:
- **Raw S3 Detected Peaks:** **61 peaks** ($HR = 120.6 \pm 36.8$ bpm)
- **Filtered S3 Detected Peaks:** **36 peaks** ($HR = 71.6 \pm 1.7$ bpm)
- **Matched Cardiac Pulses:** Exactly 36 pulses matched between filtered and raw candidates within 50 ms.

**Representative Matched Pulses:**

| Pulse # | Peak Time Raw ($t_{raw}$) | Peak Time Filt ($t_{filt}$) | $\Delta t$ (ms) | Amp Raw | Amp Filt | $\Delta \text{Amp}$ (%) | Width Raw (s) | Width Filt (s) | $\Delta \text{Width}$ (ms) |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **1** | 0.120 s | 0.135 s | $+15.0$ ms | 1.6355 | 0.9401 | $-42.5\%$ | 0.163 s | 0.194 s | $+31.4$ ms |
| **3** | 1.820 s | 1.820 s | $\mathbf{0.0}$ ms | 1.7312 | 0.8796 | $-49.2\%$ | 0.242 s | 0.214 s | $-27.6$ ms |
| **7** | 5.225 s | 5.250 s | $+25.0$ ms | 1.7324 | 0.8723 | $-49.7\%$ | 0.247 s | 0.221 s | $-26.4$ ms |
| **10** | 7.770 s | 7.800 s | $+30.0$ ms | 2.1221 | 1.1679 | $-45.0\%$ | 0.297 s | 0.210 s | $-86.8$ ms |
| **18** | 14.400 s | 14.410 s | $+10.0$ ms | 1.4068 | 0.7524 | $-46.5\%$ | 0.227 s | 0.215 s | $-12.0$ ms |
| **27** | 21.810 s | 21.845 s | $+35.0$ ms | 1.6252 | 0.8310 | $-48.9\%$ | 0.143 s | 0.204 s | $+61.3$ ms |
| **30** | 24.440 s | 24.395 s | $\mathbf{-45.0}$ ms | 1.7353 | 0.9235 | $-46.8\%$ | 0.212 s | 0.223 s | $+11.6$ ms |
| **36** | 29.455 s | 29.475 s | $+20.0$ ms | 1.9805 | 1.0516 | $-46.9\%$ | 0.148 s | 0.157 s | $+9.5$ ms |
| **Overall** | — | — | **Mean: $+7.08$ ms** ($\sigma = 18.57$ ms, max: $45.00$ ms) | — | — | **Mean: $-48.65\%$** | — | — | **Mean: $+5.54$ ms** |

##### 4. Explicit Evaluation of Pre-Application Criteria (Pass / Fail)
1. **Average Timing Shift Criterion ($\le 10$ ms):** **PASSED.** The mean timing shift across all 36 pulses was $+7.08$ ms. Forward-backward filtering (`filtfilt`) guarantees zero group delay, eliminating systematic phase lag.
2. **Individual Pulse Timing Shift Criterion ($<20$ ms):** **FAILED.** The standard deviation was $18.57$ ms and maximum absolute timing shift was $45.00$ ms. On individual cardiac cycles, local noise spikes in raw S3 displaced the detected local maximum away from the true physiological peak summit.
3. **Peak Amplitude Retention Criterion ($<20\%$ change):** **FAILED.** Mean amplitude attenuation was $-48.65\%$. Raw peaks were riding on noise crests and baseline offset; the filter removed both noise and high-frequency harmonics that sharpen the peak.

##### 5. Critical Critique: False Detections vs. Missed True Peaks
- **No Claim of Universal Success:** The filter is **not** universally successful. While it eliminates out-of-band high-frequency noise spikes, the **$-48.65\%$** amplitude attenuation and **$45.00$ ms** maximum absolute timing shift represent substantial morphology distortion. In clinical applications requiring pulse transit time (PTT) or contour analysis, this degree of distortion introduces significant error.
- **Reduced Peak Count is NOT Alone Proof of Improvement:** A reduction from 61 to 36 peaks cannot automatically be assumed positive. Aggressive lowpass filtering reduces peak prominence and smooths away sharp transitions. In patients with cardiac arrhythmias or low pulse amplitudes, lowpass filtering can easily suppress real beats below detection thresholds, causing **false negative missed beats**.
- **Evidence for True 36 Cycles in S3:** In this specific recording, the 36 filtered pulses correspond to an extraordinarily regular inter-beat interval ($IBI = 0.838 \pm 0.020$ s, equivalent to $71.6 \pm 1.7$ bpm), matching the independent autocorrelation lag estimate ($0.850$ s $\rightarrow 70.6$ bpm). This corroborates that 36 represents an algorithmic recovery of the fundamental rhythm, rather than proving ground truth.

##### 6. What Remains Uncertain & Ground Truth Limitations
- **No Confirmed Genuine Beats Without Independent Ground Truth:** Without simultaneous reference ECG (R-wave gold standard) or an invasive arterial line recording, detected peaks **cannot be certified as confirmed genuine beats**, and we **cannot claim the filtered waveform is physiologically true**.
- **Unreliable Raw Measurements:** True raw systolic peak amplitude and high-frequency dicrotic notch inflection points cannot be measured on raw S3 without uncorrectable uncertainty.
- **Recommended Additional Check:** Apply the exact same filter to clean benchmark recording S1 to quantify the filter's own distortion profile and establish an empirical baseline.

---

#### Q1C. Spectrum and Sampling Thought Experiment

##### Scenario
- Useful physiological signal: **0 to 30 Hz**
- Periodic disturbance: fundamental at **10 Hz** (with harmonics at 20, 30, 40, ... Hz)
- Motion artifact band: **0.5 to 2.0 Hz**
- Sampling frequency: $F_s = 200$ Hz (Nyquist limit = 100 Hz)
- Flaw: **NO analog prefilter** before the ADC.

##### Annotated Spectrum Sketch (0–100 Hz)
Programmatically rendered in [fig8_q1c_spectrum_sketch.png](../outputs/fig8_q1c_spectrum_sketch.png).

##### Plain-Language Engineering Explanations
1. **Components That Overlap Potentially Useful Signal:**
   - The **10 Hz, 20 Hz, and 30 Hz disturbance harmonics** sit directly inside the 0–30 Hz useful physiological band.
   - The **0.5–2.0 Hz motion artifact** directly overlaps the cardiac fundamental ($0.8$–$2.5$ Hz, corresponding to 50–150 bpm).
2. **What a Digital Filter CAN Remove:**
   - Digital lowpass filtering can cleanly remove disturbance harmonics above 30 Hz (e.g. 40, 50, 60 Hz).
   - Highpass filtering can remove DC baseline drift below 0.1 Hz.
3. **What a Digital Filter MIGHT DAMAGE:**
   - A 10 Hz notch filter excises the disturbance but also removes legitimate physiological harmonics, distorting the systolic upstroke slope ($dP/dt_{max}$).
   - Linear filtering of the 0.5–2.0 Hz band removes motion artifact but inevitably destroys the pulse fundamental itself.
4. **Nyquist & The Absence of an Analog Anti-Alias Filter (Crucial Distinction):**
   - At $F_s = 200$ Hz, the Nyquist folding frequency is strictly $100$ Hz.
   - **Specified In-Band Disturbance:** The prompt specifies disturbance harmonics at 10, 20, 30, ... 100 Hz within the Nyquist band.
   - **Unspecified Out-of-Band Energy (>100 Hz):** Because there is **NO analog prefilter**, any external input energy above 100 Hz (e.g. ambient lighting flicker at 120 Hz, switching power supply ripple at >100 Hz, or higher harmonics) folds back (aliases) into the 0–100 Hz digital spectrum:
     $$f_{\text{alias}} = |f_{\text{input}} - k \cdot 200|$$
     For example, 120 Hz ambient flicker aliases to $|120 - 200| = 80$ Hz. A 190 Hz tone aliases to $|190 - 200| = 10$ Hz, mimicking the 10 Hz disturbance. A 201 Hz tone aliases to $1$ Hz, directly corrupting the pulse fundamental! Once sampled, aliased noise is mathematically indistinguishable from real physiological signals.
5. **What Must Be Prevented or Measured Earlier in the Chain:**
   - **Hardware Anti-Aliasing (Non-Negotiable):** An analog lowpass filter (e.g. 2nd-order Sallen-Key, $f_c \approx 35\text{–}40\,\mathrm{Hz}$) must precede the ADC to guarantee $>40\text{ dB}$ attenuation at frequencies $>100\text{ Hz}$.
   - **Optical & Mechanical Design:** Optical baffling to block ambient light flicker and mechanical form-factor design to stabilize skin-sensor contact.
   - **Sensor Motion Reference:** A 3-axis accelerometer co-located with the optical sensor to provide a reference signal for multi-channel adaptive noise cancellation (NLMS).
6. **Prioritized Filtering Strategy:**
   - **Priority 1 (Hardware):** Analog anti-aliasing lowpass filter before the ADC.
   - **Priority 2 (Firmware/Software):** Narrowband adaptive notch filter at 10 Hz (with minimal notch bandwidth $\Delta f \le 0.5\text{ Hz}$ to preserve adjacent harmonics).
   - **Priority 3 (Software):** Multi-channel adaptive motion cancellation (NLMS) using accelerometer reference signals.

---

### Case 2 — Trace the Fault Through the Whole System

#### Simplified Acquisition Chain Model
$$\text{Tissue/Contact} \rightarrow \text{Photodiode/TIA} \rightarrow \text{Analog Filter} \rightarrow \text{ADC Sampling} \rightarrow \text{Firmware Buffering} \rightarrow \text{Data Packets} \rightarrow \text{Software Processing} \rightarrow \text{Event Decisions}$$

#### Suspicious Observation 1: Broadband HF Noise in S3 (9.36% Power >30 Hz)
1. **Two Plausible Fault Locations at Different Stages:**
   - *Stage 2 (Optical Sensor & TIA):* Thermal (Johnson-Nyquist) noise from large TIA feedback resistor ($R_f > 1\,\mathrm{M}\Omega$) or high-frequency gain peaking due to photodiode junction capacitance.
   - *Stage 4 (ADC & Voltage Reference):* Missing decoupling capacitor on ADC reference voltage pin ($V_{\text{ref}}$ rail jitter) or ADC input impedance mismatch causing quantization bit fluttering.
2. **Evidence to Request to Distinguish Them:**
   - Request oscilloscope captures at the physical analog TIA output pin vs. the ADC input pin, and inspect raw ADC register dumps.
   - If the analog signal at the ADC pin is quiet but digital counts flutter $\rightarrow$ Stage 4 (ADC). If the TIA analog pin itself is noisy $\rightarrow$ Stage 2 (TIA).
3. **Hardware Action & Software Safe-Failure Rule:**
   - *Hardware Action:* Add a passive RC low-pass pole ($R = 1\,\mathrm{k}\Omega, C = 4.7\,\mathrm{nF} \rightarrow f_c \approx 34\,\mathrm{Hz}$) directly before the ADC input pin; add guard ring shielding to photodiode traces.
   - *Software Rule:* Compute high-frequency spectral ratio $\rho_{\text{HF}} = P_{>30\,\mathrm{Hz}} / P_{\text{total}}$. If $\rho_{\text{HF}} > 5.0\%$, assert `FLAG_EXCESSIVE_HF_NOISE`, restrict outputs to narrow-bandpass heart rate, and suppress morphology metrics.
4. **Verification Test:**
   - Measure an artificial optical phantom (stationary LED calibrator) across temperature extremes ($0^\circ\mathrm{C}\text{ to }45^\circ\mathrm{C}$). Confirm HF power fraction remains $<0.10\%$.

---

#### Suspicious Observation 2: Missing Packets 20 & 21 in S5 (200 Samples Lost, $t \in [10.0, 11.0]\,\mathrm{s}$)
1. **Two Plausible Fault Locations at Different Stages:**
   - *Stage 5 (Firmware Buffering & Task Scheduling):* Microcontroller ring buffer overflow caused by interrupt starvation (e.g. flash memory erase/write or BLE advertising burst blocking DMA transfer).
   - *Stage 6 (Data Packets & Wireless Transport):* Packet drop over wireless transport (Bluetooth Low Energy or UDP) lacking sequence acknowledgment and retransmission (ARQ).
2. **Evidence to Request to Distinguish Them:**
   - Request microcontroller internal error counters (`dma_overflow_count`, `buffer_full_count`) and Bluetooth transport packet ACK/NACK logs.
   - If the transmitter logged sequence numbers 20 and 21 but the receiver did not see them $\rightarrow$ Stage 6 (Transport). If the transmitter internal queue shows dropped frames $\rightarrow$ Stage 5 (Firmware).
3. **Hardware Action & Software Safe-Failure Rule:**
   - *Hardware/Firmware Action:* Increase DMA ring buffer depth, implement double-buffering, and enable transport packet retransmission.
   - *Software Rule:* Enforce packet sequence continuity check. If $\Delta \text{seq} > 1$, insert exact number of `NaN` samples ($100 \times (\Delta \text{seq} - 1)$) and assert `FLAG_DATA_GAP_ACTIVE`. Strictly forbid bridging or interpolating IBI calculations across gaps $>250$ ms.
4. **Verification Test:**
   - Run an 8-hour communication stress-test under 100% bus utilization (maximum BLE advertising rate and simultaneous flash writes). Verify zero dropped packets over $10^6$ packets.

---

#### Priority Action Checklist (The First Three Checks):
1. **Check 1 (Packet Transport Logs):** Inspect firmware buffer drop counters and BLE ACK/NACK logs to isolate why packets 20–21 dropped in S5.
2. **Check 2 (Analog Signal Path Probing):** Measure the physical TIA output pin on S3 with an oscilloscope to establish whether noise originates before or inside the ADC.
3. **Check 3 (Firmware Gap Flagging):** Implement immediate firmware sequence gap detection to guarantee missing packets are injected as explicit `NaN`s rather than joined seamlessly.

---

#### Team Recommendation (3–5 Sentences):
> All five recordings exhibit an intact underlying cardiac rhythm around ~71 bpm, but S3 is severely degraded by stationary broadband electronic noise and S5 contains an unannounced 1-second transmission drop (200 samples). It is presently uncertain whether the S3 disturbance originates in the transimpedance amplifier or ADC reference rail, and whether S5 dropped packets at the sensor buffer or over the RF transmission link. Under no circumstances should pulse rate, peak timing, or blood volume metrics be reported across the S5 gap interval ($t = 10.0$–$11.0$ s), and morphological indices must not be reported on raw S3 without bandpass filtering. Our immediate next experiment is to probe the analog TIA output pin on the benchtop to locate the noise injection point and run an 8-hour communication stress-test on the firmware buffer.

---

### Case 3 — Judgment Situations

#### Situation A: Request to Hide a Low-Quality Flag Before a Demo
> **Immediate Action & Team Communication (2–3 sentences):**  
> I would refuse to hide the quality flag and keep it clearly visible on the demo display. In physiological monitoring, suppressing a validity flag transforms an honest system limitation into a patient-safety hazard, as clinicians or downstream algorithms would mistake corrupted noise artifacts for true cardiovascular events. I would explain to the team that transparently showcasing our robust quality index (e.g. displaying *"Signal Quality Low — Motion Detected / Recalibrating"* rather than erratic heart rates) demonstrates engineering maturity, builds regulatory credibility, and showcases superior algorithmic safety to investors and clinical partners.

#### Situation B: Mentor Points Out Filter Comparison Excluded Difficult Samples
> **Immediate Action & Update of Conclusions (2–3 sentences):**  
> I would immediately write a regression script to evaluate the filter across the entire dataset—including all noisy, clipped, and gap-adjacent epochs—and compute the full error distribution without selective filtering. If the mentor's concern is substantiated and the filter fails on difficult sections (e.g. causing edge ringing across gaps or hallucinating pulses in noise), I would immediately withdraw the universal performance claim, document the specific failure boundaries in our technical report, and reframe the filter's operational envelope as conditionally valid only when minimum input SNR thresholds are satisfied.

---

## 3. Submission Artifacts & AI Disclosure

### AI Disclosure & Methodology Statement

| Item | Detail |
|---|---|
| **Tools used** | ChatGPT (OpenAI) and Antigravity (Google DeepMind) |
| **Specific AI contributions** | **ChatGPT:** Assisted with early conceptual exploration of optical sensor noise sources, drafting preliminary explanations of Nyquist aliasing trade-offs, and suggesting initial analytical structure.<br>**Antigravity:** Assisted with agentic workflow automation, generating boilerplate Python code for Matplotlib visual formatting, drafting multi-panel layout scripts, and formatting markdown tables. |
| **Candidate's review, testing & engineering judgment** | 1. **Data Integrity Audit:** The candidate independently verified all packet sequencing logic against `candidate_ppg_packets.json`, proving that packets 20 and 21 are missing from S5 (200 samples, 1.0 s gap) and confirming that nominal timestamps follow $t_0 = fsi/200.0$ without silent interpolation.<br>2. **Filter & Phase Verification:** The candidate designed the 201-tap linear-phase FIR filter parameters and verified zero-phase execution (`filtfilt`) to guarantee zero group delay.<br>3. **Peak Detection & Quality Boundary Enforcement:** The candidate validated peak detection prominence thresholds, inter-beat intervals, and verified that beat intervals spanning the S5 gap are strictly quarantined as invalid.<br>4. **Systems-Engineering Diagnosis:** The candidate formulated the diagnostic fault trees across the physical hardware chain (TIA feedback thermal noise vs. ADC $V_{ref}$ rail jitter vs. firmware DMA buffer overflow) and established the pre-application test criteria.<br>5. **Execution & Reproducibility:** The candidate verified end-to-end execution of all scripts, notebooks, and generated plots. |
| **Which claims are least trusted / cannot be proven by this dataset** | 1. **Hardware attribution of S3 noise:** While temporal stationarity strongly supports an analog front-end or ADC source, it *cannot be proven* without physical oscilloscope probing on the circuit board or hardware register dumps; continuous external optical flicker or motor vibration cannot be excluded from time-series alone.<br>2. **Physiological truth of filtered S3:** Without simultaneous reference ECG or invasive arterial line ground truth, we cannot prove that the filtered waveform is the exact physiological truth; the 5 Hz filter intentionally smooths away high-frequency features (such as dicrotic notch inflection). |
| **Claim not made** | We do *not* claim absolute SNR improvement, nor do we claim that reducing detected peaks from 61 to 36 is alone definitive proof of algorithmic correctness. |
