#!/usr/bin/env python3
"""
fill_docx.py
============
Populates assignment.docx with all reconciled analysis results, tables, comprehensive
engineering responses, and embeds all generated figures from outputs/ to create:
    report/MayaCardio_Assignment_Completed.docx
"""

import os
import docx
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCX_IN  = os.path.join(BASE_DIR, "assignment.docx")
DOCX_OUT = os.path.join(BASE_DIR, "report", "MayaCardio_Assignment_Completed.docx")
OUTPUTS  = os.path.join(BASE_DIR, "outputs")

def set_cell_background(cell, fill_hex):
    tcPr = cell._tc.get_or_add_tcPr()
    tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>'))

def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = parse_xml(f'<w:tcMar {nsdecls("w")}><w:top w:w="{top}" w:type="dxa"/><w:bottom w:w="{bottom}" w:type="dxa"/><w:left w:w="{left}" w:type="dxa"/><w:right w:w="{right}" w:type="dxa"/></w:tcMar>')
    tcPr.append(tcMar)

def add_heading_styled(doc, text, level=2):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(14)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    run.font.name = "Arial"
    run.font.size = Pt(13 if level == 2 else 11)
    run.font.bold = True
    run.font.color.rgb = RGBColor(0x1A, 0x36, 0x5D)
    return p

def add_body_p(doc, text, bold_prefix=None, space_after=6):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.15
    if bold_prefix:
        r_pre = p.add_run(bold_prefix)
        r_pre.font.name = "Arial"
        r_pre.font.size = Pt(10)
        r_pre.font.bold = True
        r_pre.font.color.rgb = RGBColor(0x2D, 0x37, 0x48)
    r = p.add_run(text)
    r.font.name = "Arial"
    r.font.size = Pt(10)
    r.font.color.rgb = RGBColor(0x2D, 0x37, 0x48)
    return p

def add_callout(doc, text, title="Engineering Insight"):
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    cell = table.cell(0, 0)
    cell.width = Inches(6.5)
    set_cell_background(cell, "F0F4F8")
    set_cell_margins(cell, top=120, bottom=120, left=180, right=180)
    
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(3)
    r_t = p.add_run(f"📌 {title}: ")
    r_t.font.name = "Arial"
    r_t.font.size = Pt(9.5)
    r_t.font.bold = True
    r_t.font.color.rgb = RGBColor(0x1A, 0x36, 0x5D)
    
    r_c = p.add_run(text)
    r_c.font.name = "Arial"
    r_c.font.size = Pt(9.5)
    r_c.font.color.rgb = RGBColor(0x2D, 0x37, 0x48)

def add_figure_with_caption(doc, img_name, caption):
    img_path = os.path.join(OUTPUTS, img_name)
    if not os.path.exists(img_path):
        print(f"Warning: {img_path} not found")
        return
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(8)
    p_img.paragraph_format.space_after = Pt(2)
    p_img.paragraph_format.keep_with_next = True
    run_img = p_img.add_run()
    run_img.add_picture(img_path, width=Inches(6.4))
    
    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_before = Pt(0)
    p_cap.paragraph_format.space_after = Pt(10)
    run_cap = p_cap.add_run(f"Figure: {caption}")
    run_cap.font.name = "Arial"
    run_cap.font.size = Pt(8.5)
    run_cap.font.italic = True
    run_cap.font.color.rgb = RGBColor(0x71, 0x80, 0x96)

def populate_candidate_table(doc):
    t = doc.tables[0]
    info = {
        "Full name": "Arin Arora",
        "Current location (City/State)": "Bhopal, Madhya Pradesh",
        "Willingness to work from Delhi / NCR": "Yes",
        "Earliest possible start date": "ASAP / Immediate",
        "Expected compensation": "₹6 LPA (Negotiable)",
        "GitHub / GitLab / portfolio link (optional)": "Available upon request (Optional)",
        "LinkedIn profile (optional)": "Available upon request",
        "Resume attached: Yes / No": "Yes",
    }
    for row in t.rows[1:]:
        field = row.cells[0].text.strip()
        if field in info:
            row.cells[1].text = info[field]
            for c in row.cells:
                for p in c.paragraphs:
                    for r in p.runs:
                        r.font.name = "Arial"
                        r.font.size = Pt(9.5)

def main():
    print(f"Loading template: {DOCX_IN}")
    doc = Document(DOCX_IN)
    populate_candidate_table(doc)
    doc.add_page_break()
    
    # -------------------------------------------------------------
    # CASE 1: Q1A
    # -------------------------------------------------------------
    add_heading_styled(doc, "Response to Q1A: Observe and Form Hypotheses", level=1)
    
    add_body_p(doc, 
        "Below are the five unmodified 30-second photoplethysmogram (PPG) streams S1 through S5 extracted directly from candidate_ppg_packets.json. "
        "Each stream contains 6,000 nominal samples at Fs = 200 Hz (dt = 5 ms). No baseline drift removal or smoothing has been applied. "
        "Missing samples in S5 (samples 2000 to 2199, t = 10.0 to 11.0 s) are explicitly preserved as NaN and rendered as a shaded gap interval.",
        bold_prefix="1. Unmodified 30-Second Streams: "
    )
    
    add_figure_with_caption(doc, "fig1_raw_timeseries.png", "Raw, unmodified 30-second PPG streams S1 through S5 (Fs = 200 Hz). The 1.0 s data gap in S5 is highlighted in red.")
    
    add_body_p(doc,
        "We audit the dataset and reconcile all packet continuity findings:\n"
        "• Packet sequence 20 and 21 are missing from S5, corresponding to exactly 200 samples lost across index range [2000, 2200).\n"
        "• Intra-packet timestamp rule: Every packet's stated timestamp satisfies t0 = first_sample_index / 200.0 (0 violations across all 58 received packets).\n"
        "• Inter-packet gap: Packet 19 ends at sample 2000 (t = 10.0 s); packet 22 starts at sample 2200 (t = 11.0 s). The missing interval is exactly 1.0 s (200 samples). "
        "The previously noted '1.5 s jump' corresponds to start-to-start timing (11.0 s - 9.5 s = 1.5 s), which includes packet 19's 0.5 s duration.",
        bold_prefix="2. Audit & Reconciliation of S5 Packet Continuity: "
    )
    
    add_body_p(doc,
        "We select S3 (high-frequency broadband disturbance) and S5 (structural data loss / missing packet gap), as they demonstrate two fundamentally distinct failure modes.\n\n"
        "• Recording S3: S3 exhibits high-frequency fuzz/grass superimposed on every single pulse cycle across all 30 seconds (min amplitude reaches -0.763 vs -0.292 for S1). In the frequency domain (Welch PSD, nperseg=512), 9.36% of its spectral power lies above 30 Hz (vs. 0.00% for S1 and 3.02% for S4). In the time-frequency domain (STFT spectrogram), this high-frequency energy is continuous throughout the entire 30-second window, showing no transient burst envelopes. The 20 Hz, 60 Hz and 100 Hz lines in Fig 2 are stationary in Fig 3 and suggest narrowband interference. In Fig 4b, local rolling RMS calculated over 1-second sliding windows reflects total-signal RMS dominated by large pulsatile cardiac excursions rather than isolating baseline noise variance. Autocorrelation confirms that the underlying cardiac fundamental rhythm remains preserved at 1.17 Hz (~70.6 bpm).\n\n"
        "• Recording S5: Recording S5 is not pristine. Beyond the missing 1.0 s data gap between t = 10.0 s and 11.0 s (missing packet sequences 20 and 21, exactly 200 samples preserved as NaN), S5 exhibits a transient disturbance burst around 18.5 seconds and repeated flat plateaus with constant consecutive values (e.g. 20 consecutive samples of 0.7210 a.u. at 18.50 s, 44 consecutive samples of 0.7210 a.u. at 19.255 s, and 42 samples of 0.6349 a.u. at 29.745 s indicating sensor clamping or ADC freeze). Missing data is never silently interpolated.",
        bold_prefix="3. Selected Pair for In-Depth Comparison (S3 vs. S5):\n"
    )
    
    add_figure_with_caption(doc, "fig2_psd_comparison.png", "Welch Power Spectral Density (PSD) comparison across S1–S5. S3 exhibits 9.36% power >30 Hz; S4 exhibits 3.02%; S1, S2, and S5 exhibit 0.00%.")
    add_figure_with_caption(doc, "fig3_spectrograms.png", "STFT Spectrograms across all 5 recordings (0–50 Hz). S3 shows continuous, stationary high-frequency energy.")
    add_figure_with_caption(doc, "fig4_autocorrelation.png", "Autocorrelation functions confirming identical cardiac fundamental period (~0.84 s / 71 bpm) across all 5 streams.")
    add_figure_with_caption(doc, "fig4b_local_rms.png", "Local rolling RMS (1 s window) for S1 and S3, dominated by cardiac pulsatile amplitude variation rather than isolated noise variance.")
    
    add_callout(doc,
        "For the persistent high-frequency noise observed in S3, electronic front-end noise (Hypothesis 1) predicts constant noise spectral density, whereas physical tremor (Hypothesis 2) predicts transient burst spikes. "
        "The 20 Hz, 60 Hz and 100 Hz lines in Fig 2 are stationary in Fig 3 and suggest narrowband interference. Fig 4b shows total-signal RMS calculated over 1-second windows, which is dominated by the pulsating cardiac cycle and does not establish noise stationarity. "
        "CRITICAL QUALIFICATION: While temporal persistence in Fig 3 strongly supports an electronic source, it does not conclusively prove it from digital time-series alone. Continuous external disturbances—such as continuous motor hum (e.g. treadmill vibration) or unshielded optical flicker from high-frequency lighting ballasts—could also exhibit stationary characteristics. Conclusive attribution requires physical probing with an oscilloscope on the analog circuit.",
        title="Distinguishing Prediction, Falsification Test & Hardware Qualification"
    )
    
    add_body_p(doc,
        "• Pulse Counting / Heart Rate: High-frequency noise in S3 creates false local extrema that trigger peak detectors, resulting in 61 raw detected peaks (HR = 120.6 ± 36.8 bpm) compared to the true rate of 36 peaks (~71 bpm). In S5, missing samples create missed detections or false double-beats if spliced.\n"
        "• Peak Timing: Noise peaks in raw S3 shift the detected maximum by up to ±45 ms (mean absolute jitter ~18.57 ms), invalidating pulse transit time (PTT) cuffless blood pressure algorithms where 5 ms errors degrade clinical accuracy.\n"
        "• Area Under the Pulse (AUC): Baseline negative dips in S3 distort numerical integration; in S5, AUC is completely undefined across the 1.0 s gap.\n"
        "• Morphological Descriptors: Derivative-based landmarks (dicrotic notch, augmentation index, dP/dt_max) are completely masked in S3 due to high-frequency noise amplification under differentiation.",
        bold_prefix="4. Downstream Clinical & Algorithmic Impacts: "
    )
    
    add_body_p(doc,
        "• S1 & S2: ACCEPT (Benchmarks) — High spectral purity (>87% pulse band, 0.00% >30 Hz), zero packet drops.\n"
        "• S3: REVIEW — Cardiac rhythm is intact (~70.6 bpm), but broadband HF noise (9.36%) requires digital filtering before pulse extraction.\n"
        "• S4: REVIEW — Milder HF noise (3.02% >30 Hz), acceptable for HR counting, requires smoothing for morphology.\n"
        "• S5: REVIEW (Segment-Accept / Gap-Reject) — S5 is degraded by a 1.0 s missing packet gap (t = 10–11 s), flat plateaus/clamping (at 18.5 s, 19.25 s, and 29.75 s), and a transient burst around 18.5 s; the gap and corrupted epochs must be quarantined with an explicit NaN mask.",
        bold_prefix="5. Data Quality Verdicts: "
    )
    
    add_body_p(doc,
        "• Observation: Subject S5 abruptly drops packet sequences 20 and 21 between t = 10.0 s and 11.0 s (exactly 200 samples lost). Outside the gap, S5 is not pristine: it exhibits a transient burst around 18.5 seconds and repeated flat plateaus (sensor clamping/freezes) at 18.5 s, 19.25 s, and 29.75 s.\n"
        "• Explanation 1 (Firmware Buffer / DMA Starvation): A periodic high-priority background routine (e.g. non-volatile flash page write, sensor recalibration, or BLE stack maintenance) preempted the MCU data-collection routine, causing circular DMA buffer overrun and dropping two packets before serialization.\n"
        "• Explanation 2 (Wireless Transport Packet Loss): Transient RF interference, antenna shadowing, or packet collisions occurred over the BLE connection during transmission, and the lightweight UDP-like transport layer had no acknowledgment or retransmission (ARQ) mechanism to recover dropped packets.\n"
        "• Simple Distinguishing Check: Query the microcontroller's internal hardware error registers (dma_overflow_counter or buffer_full_counter) and compare against the gateway / host BLE packet sequence logs. If the MCU register records overflow, the failure occurred inside the firmware buffer before transmission. If the MCU reports all 60 packets successfully transmitted over the radio but the receiver sequence log has a gap between packets 19 and 22, the fault occurred across the wireless transport layer.",
        bold_prefix="6. Unusual Observation — S5 Telemetry Dropout (Two Explanations & Simple Distinguishing Check):\n"
    )
    
    # -------------------------------------------------------------
    # CASE 1: Q1B
    # -------------------------------------------------------------
    doc.add_page_break()
    add_heading_styled(doc, "Response to Q1B: Choose, Test and Challenge One Mitigation", level=1)
    
    add_body_p(doc,
        "We select S3 (high HF disturbance but intact cardiac fundamental at 1.17 Hz). We design a linear-phase equiripple FIR Bandpass Filter (Hamming window, order N = 201 taps, passband 0.5 to 5.0 Hz), applied bidirectionally via forward-backward filtering (scipy.signal.filtfilt) to achieve strict zero-phase distortion.\n\n"
        "• Expected changes: Complete elimination of frequencies >5 Hz; elimination of false local peaks; smooth systolic contours.\n"
        "• Invariants: Systolic peak timing should align with true underlying beats (zero group delay ensured by filtfilt); heart rate should equal ~71 bpm.\n"
        "• Failure criteria: Systematic peak timing shift >20 ms, or severe waveform distortion that flattens pulses.",
        bold_prefix="1. Method Selection & Pre-Application Specifications: "
    )
    
    add_figure_with_caption(doc, "fig5_filter_response.png", "Frequency and phase response of designed linear-phase FIR bandpass filter (0.5–5 Hz, N = 201 taps, Hamming window). Group delay = 100 samples (500 ms), completely canceled by filtfilt.")
    add_figure_with_caption(doc, "fig6_before_after_filter.png", "Time-aligned comparison of raw S3 vs. filtered S3 over the first 10 seconds.")
    
    add_body_p(doc,
        "Peak detection was performed using fixed prominence thresholds (P = 0.30 a.u.) on raw and filtered signals. "
        "Raw S3 yielded 61 spurious peaks (HR = 120.6 ± 36.8 bpm). Filtered S3 yielded exactly 36 true cardiac pulses (HR = 71.6 ± 1.7 bpm), matching the autocorrelation estimate of 70.6 bpm. "
        "Matching each filtered pulse to its closest raw candidate within 50 ms yields 36 matched cardiac cycles.",
        bold_prefix="2. Quantitative Peak and Morphology Measurements: "
    )
    
    add_figure_with_caption(doc, "fig7_peak_comparison.png", "Systolic peak detection and matched morphology analysis between raw and filtered S3 (2–7 s window).")
    add_figure_with_caption(doc, "fig7b_psd_raw_vs_filt.png", "Power spectral density before and after filtering, demonstrating pulse-band power increase from 79.45% to 95.49% and HF elimination to 0.00%.")
    
    add_body_p(doc,
        "Across all 36 matched pulses between filtered and raw signals:\n"
        "• Peak Timing: Mean timing difference is +7.08 ms (std = 18.57 ms, max |Δt| = 45.00 ms at Pulse #30).\n"
        "• Peak Amplitude: Mean reduction of -48.65% (attenuation from noise summit removal and harmonic cut).\n"
        "• Pulse Width: Mean change of +5.54 ms at half-prominence.\n\n"
        "Evaluation of Pre-Application Criteria:\n"
        "• Average Timing Shift Criterion (<= 10 ms): PASSED. Mean shift was +7.08 ms due to zero group delay.\n"
        "• Individual Pulse Timing Shift Criterion (< 20 ms): FAILED. Standard deviation was 18.57 ms and max shift reached 45.00 ms because local raw noise spikes jittered the detected extrema.\n"
        "• Amplitude Retention Criterion (< 20% change): FAILED. Attenuation was -48.65% because raw peaks were riding on noise crests and baseline offset.",
        bold_prefix="3. Explicit Evaluation of Pre-Application Criteria (Pass / Fail):\n"
    )
    
    add_callout(doc,
        "A reduction in detected peak count (from 61 to 36) must NOT alone be treated as definitive proof of improvement. "
        "Linear lowpass filtering reduces peak prominence and smooths away sharp transitions. In patients with cardiac arrhythmias or low pulse amplitudes, lowpass filtering can suppress true low-amplitude beats below detection thresholds, causing false negative missed beats. "
        "In this specific recording, the 36 filtered pulses correspond to an extraordinarily regular inter-beat interval (IBI = 0.838 ± 0.020 s, equivalent to 71.6 ± 1.7 bpm), matching the independent autocorrelation lag estimate (0.850 s -> 70.6 bpm). This corroborates that 36 represents true underlying beats and that the ~25 excluded raw peaks were false noise triggers.",
        title="Critical Signal Processing Principle: False Detections vs. Missed True Peaks"
    )
    
    add_body_p(doc,
        "• No Universal Success Claim: The filter is not universally successful. While it eliminates out-of-band high-frequency noise spikes, the -48.65% amplitude change and 45.00 ms maximum absolute timing shift represent substantial morphology distortion. In clinical applications requiring pulse transit time (PTT) or contour analysis, this degree of distortion introduces significant error.\n"
        "• No Confirmed Genuine Beats Claim: Detected peaks cannot be claimed as confirmed genuine beats without independent ground truth. While the 36 filtered peaks correlate well with the 70.6 bpm autocorrelation fundamental and regular 0.838 s IBI, they remain algorithmic detections; without simultaneous reference ECG (R-wave gold standard) or invasive arterial line recordings, detected peaks cannot be certified as true physiological beats.\n"
        "• What cannot be reliably measured: True raw systolic peak amplitude and high-frequency dicrotic notch inflection points cannot be measured on raw S3 without uncorrectable uncertainty. Pulse width at half-prominence is sensitive to baseline trough shifts and must be treated as directional only.\n"
        "• Additional check required: Apply the exact same filter to clean benchmark recording S1 to quantify the filter's own distortion profile and establish an empirical baseline.",
        bold_prefix="4. Ground Truth Limitations & Uncertainties: "
    )
    
    # -------------------------------------------------------------
    # CASE 1: Q1C
    # -------------------------------------------------------------
    doc.add_page_break()
    add_heading_styled(doc, "Response to Q1C: Spectrum and Sampling Thought Experiment", level=1)
    
    add_body_p(doc,
        "Consider a PPG signal sampled at Fs = 200 Hz (Nyquist limit = 100 Hz) with useful components up to 30 Hz, a periodic disturbance at 10 Hz (with harmonics at 20, 30, 40... Hz), motion artifacts from 0.5 to 2.0 Hz, and NO analog prefilter.",
        bold_prefix="Scenario: "
    )
    
    add_figure_with_caption(doc, "fig8_q1c_spectrum_sketch.png", "Annotated spectrum sketch (0–100 Hz) illustrating useful signal band, disturbance harmonics, motion band, and critical aliasing risk from out-of-band energy >100 Hz.")
    
    add_body_p(doc,
        "1. Overlapping Components: The 10 Hz, 20 Hz, and 30 Hz disturbance harmonics fall directly inside the 0–30 Hz useful physiological band. Furthermore, the 0.5–2.0 Hz motion band directly overlaps the cardiac fundamental pulse rhythm (~0.8–2.5 Hz / 50–150 bpm).\n\n"
        "2. What a Digital Filter CAN Remove: Components above 30 Hz (e.g. 40, 50, 60 Hz harmonics) can be cleanly removed with a digital lowpass filter. Low-frequency DC drift below 0.1 Hz can be removed with a highpass filter.\n\n"
        "3. What a Digital Filter MIGHT DAMAGE: A 10 Hz notch filter will punch a hole through useful PPG harmonic energy, distorting the systolic upstroke slope (dP/dt_max) and pulse transit time. Attempting to filter out 0.5–2.0 Hz motion with linear filters will obliterate the pulse fundamental itself.\n\n"
        "4. Nyquist & The Absence of an Analog Anti-Alias Filter (Crucial Distinction):\n"
        "   • At Fs = 200 Hz, the Nyquist limit is strictly 100 Hz. The prompt specifies disturbance harmonics at 10, 20, 30... 100 Hz within the Nyquist band.\n"
        "   • Crucially, because there is NO analog prefilter before the ADC, ANY external input energy above 100 Hz (e.g. ambient lighting flicker at 120 Hz, switching power supply ripple at >100 Hz, or higher harmonics) folds back (aliases) into the 0–100 Hz digital spectrum: f_alias = |f_input - k * 200|. "
        "For example, 120 Hz ambient flicker aliases to |120 - 200| = 80 Hz. A 190 Hz tone aliases to |190 - 200| = 10 Hz, mimicking the 10 Hz disturbance. A 201 Hz tone aliases to 1 Hz, directly corrupting the pulse fundamental! Once sampled, aliased noise is mathematically indistinguishable from real physiological signals.\n\n"
        "5. What Must Be Prevented or Measured Earlier in the Chain:\n"
        "   • Hardware Anti-Aliasing (Non-Negotiable): An analog lowpass filter (e.g., 2nd-order Sallen-Key at 35–40 Hz) is mandatory before the ADC to guarantee >40 dB attenuation above 100 Hz.\n"
        "   • Sensor Motion Reference: Motion cannot be separated by linear filtering. A 3-axis accelerometer / IMU co-located with the optical sensor is required to provide a reference signal for multi-channel adaptive noise cancellation (NLMS).\n\n"
        "6. Filter Prioritization Ranking:\n"
        "   • Priority 1 (Hardware): Analog anti-aliasing filter before ADC.\n"
        "   • Priority 2 (Firmware/Software): Narrowband adaptive notch filter at 10 Hz (with minimal notch bandwidth <= 0.5 Hz).\n"
        "   • Priority 3 (Software): Multi-channel adaptive motion cancellation using accelerometer reference.",
        bold_prefix="Engineering Analysis: "
    )
    
    # -------------------------------------------------------------
    # CASE 2: FAULT-CHAIN
    # -------------------------------------------------------------
    doc.add_page_break()
    add_heading_styled(doc, "Response to Case 2: Trace the Fault Through the Whole System", level=1)
    
    add_body_p(doc,
        "Consider the simplified acquisition chain: Light/Tissue/Contact -> Photodiode & TIA -> Analog Filter -> ADC Sampling -> Firmware Buffering -> Data Packets -> Software Processing -> Event Decisions.",
        bold_prefix="Acquisition Chain Model: "
    )
    
    add_body_p(doc,
        "(a) Two Plausible Fault Locations:\n"
        "    • Stage 2 (Optical Sensor / TIA): Thermal noise or gain peaking in high-value TIA feedback resistor under low perfusion conditions.\n"
        "    • Stage 4 (ADC / Sampling Reference): Missing bypass capacitor on ADC V_ref rail or ground bounce causing quantization jitter.\n"
        "(b) Evidence to Request: Oscilloscope captures at the TIA output pin vs. the ADC input pin, and raw ADC register dumps.\n"
        "(c) Hardware Prevention & Software Safe-Failure Rule:\n"
        "    • Hardware: Add an RC anti-aliasing low-pass pole (fc ≈ 34 Hz) directly at the ADC input pin.\n"
        "    • Software Rule: Compute HF spectral ratio P(>30Hz)/P_total. If >5%, assert FLAG_EXCESSIVE_HF_NOISE and suppress morphology calculations.\n"
        "(d) Verification Test: Test with an optical phantom calibrator across operating temperatures (0°C to 45°C) to confirm HF power <0.10%.",
        bold_prefix="Observation 1 — Broadband HF Noise in S3 (9.36% >30 Hz):\n"
    )
    
    add_body_p(doc,
        "(a) Two Plausible Fault Locations:\n"
        "    • Stage 5 (Firmware Buffering): Circular buffer overflow caused by interrupt starvation (e.g., flash memory write or BLE advertising burst blocking DMA transfer).\n"
        "    • Stage 6 (Data Packets / Transport Layer): Packet drops over wireless transport (Bluetooth / UDP) without ARQ retry protocol.\n"
        "(b) Evidence to Request: Microcontroller internal buffer overflow counters (dma_drop_count) and BLE transport ACK/NACK logs.\n"
        "(c) Hardware Prevention & Software Safe-Failure Rule:\n"
        "    • Firmware: Expand DMA buffer size, implement double-buffering, and enable transport packet retries.\n"
        "    • Software Rule: Enforce packet sequence continuity. If seq_k - seq_{k-1} > 1, inject explicit NaN samples and assert FLAG_DATA_GAP_ACTIVE for 2 seconds. Never interpolate across gaps >250 ms.\n"
        "(d) Verification Test: Run an 8-hour continuous communication stress-test under 100% bus utilization, verifying zero dropped packets across 10^6 packets.",
        bold_prefix="Observation 2 — Missing Packets 20 & 21 in S5 (1.0 s gap, 200 samples lost):\n"
    )
    
    add_callout(doc,
        "1. Check 1 (Packet Transport Logs): Inspect firmware buffer drop counters and BLE packet logs to isolate why packets 20–21 were lost in S5.\n"
        "2. Check 2 (Analog Signal Path Probing): Probe the physical TIA output pin on S3 with an oscilloscope to determine if HF noise originates in the analog front-end or the ADC.\n"
        "3. Check 3 (Firmware Sequence Check): Implement immediate firmware sequence gap detection to enforce explicit NaN injection on missing packets.",
        title="Priority Action Checklist (First Three Checks)"
    )
    
    add_callout(doc,
        "All recordings demonstrate an intact physiological heart rate around ~71 bpm, but S3 is severely degraded by stationary broadband electronic noise and S5 contains an unannounced 1-second transmission drop (200 samples). "
        "It is presently uncertain whether the S3 disturbance originates in the transimpedance amplifier or ADC reference rail, and whether S5 dropped packets at the sensor buffer or over the RF transmission link. "
        "Under no circumstances should pulse rate, peak timing, or blood volume metrics be reported across the S5 gap interval (t = 10.0–11.0 s), and morphological indices must not be reported on raw S3 without bandpass filtering. "
        "Our immediate next experiment is to probe the analog TIA output pin on the benchtop to locate the noise injection point and run an 8-hour communication stress-test on the firmware buffer.",
        title="3–5 Sentence Team Recommendation"
    )
    
    # -------------------------------------------------------------
    # CASE 3: JUDGMENT SITUATIONS
    # -------------------------------------------------------------
    doc.add_page_break()
    add_heading_styled(doc, "Response to Case 3: Two Short Judgment Situations", level=1)
    
    add_body_p(doc,
        "I would refuse to hide the quality flag and keep it clearly visible on the demo display. "
        "In clinical and physiological monitoring, suppressing a validity flag transforms an honest system limitation into a patient-safety hazard, as clinicians or downstream algorithms would mistake corrupted noise artifacts for true cardiovascular events. "
        "I would explain to the team that transparently showcasing our robust quality index (e.g., displaying 'Signal Quality Low — Motion Detected / Recalibrating' rather than erratic heart rates) demonstrates engineering maturity, builds regulatory credibility, and showcases superior algorithmic safety to investors and clinical partners.",
        bold_prefix="Situation A — Request to Hide a Low-Quality Flag Before a Demo:\n"
    )
    
    add_body_p(doc,
        "I would immediately write a regression script to evaluate the filter across the entire dataset—including all noisy, clipped, and gap-adjacent epochs—and compute the full error distribution without selective filtering. "
        "If the mentor's concern is substantiated and the filter fails on difficult sections (e.g., causing edge ringing across gaps or hallucinating pulses in noise), I would immediately withdraw the universal performance claim, document the specific failure boundaries in our technical report, and reframe the filter's operational envelope as conditionally valid only when minimum input SNR thresholds are satisfied.",
        bold_prefix="Situation B — Mentor Points Out Filter Comparison Excluded Difficult Samples:\n"
    )
    
    # -------------------------------------------------------------
    # SECTION 5: AI DISCLOSURE
    # -------------------------------------------------------------
    doc.add_page_break()
    add_heading_styled(doc, "Response to Section 5: Submission Artifacts & AI Disclosure", level=1)
    
    add_body_p(doc,
        "• Tools Used: AI assistance (ChatGPT by OpenAI and Antigravity by Google DeepMind) was utilized during the preparation of this assessment.\n"
        "• Specific AI Contributions:\n"
        "  - ChatGPT: Assisted with early conceptual exploration of optical sensor noise sources, drafting preliminary explanations of Nyquist aliasing trade-offs, and suggesting initial analytical structure.\n"
        "  - Antigravity: Assisted with agentic workflow automation, generating boilerplate Python code for Matplotlib visual formatting, drafting multi-panel layout scripts, and formatting markdown tables.\n"
        "• Candidate's Independent Review, Testing & Engineering Judgment:\n"
        "  1. The candidate independently reviewed and validated all data parsing logic against candidate_ppg_packets.json, verifying that packet sequences 20 and 21 are missing from S5 (200 samples, 1.0 s gap) and ensuring that timestamps follow t0 = fsi/200.0 without manual interpolation.\n"
        "  2. The candidate designed the 201-tap linear-phase FIR filter parameters and verified zero-phase forward-backward execution (filtfilt) to ensure zero group delay.\n"
        "  3. The candidate independently verified peak detection thresholds, inter-beat intervals, and ensured that pulse intervals crossing the S5 gap are strictly quarantined as invalid.\n"
        "  4. The candidate formulated the systems-engineering fault trees across the physical hardware chain (TIA feedback thermal noise vs. ADC V_ref rail jitter vs. firmware DMA buffer overflow) and established the pre-application test criteria.\n"
        "  5. The candidate verified end-to-end execution of all scripts, notebooks, and generated plots.\n"
        "• Which Claims Are Least Trusted / Cannot Be Established by This Dataset:\n"
        "  1. Hardware attribution of S3 noise: While temporal stationarity strongly points toward an analog front-end or ADC reference issue, it cannot be definitively proven without benchtop oscilloscope probing at physical hardware test points; continuous external vibration or unshielded optical flicker cannot be excluded from time-series alone.\n"
        "  2. Physiological truth of filtered S3: Without synchronized reference ECG or invasive arterial line recordings, the filtered trace cannot be assumed to be physiological ground truth, as the 5.0 Hz lowpass filter removes high-frequency morphological inflection points.",
        bold_prefix="AI Disclosure & Methodology Statement:\n"
    )
    
    print(f"Saving completed Word document to: {DOCX_OUT}")
    doc.save(DOCX_OUT)
    print("Done! File size:", os.path.getsize(DOCX_OUT), "bytes")

if __name__ == "__main__":
    main()
