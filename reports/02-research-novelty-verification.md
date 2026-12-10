# Report 2 — Research Novelty Verification (Five Candidate Topics)

**Verification Cutoff Date:** 2026-11-21 (UTC)  
**Sources Audited:** `research-gap-finder v0.3.0` live multi-source audit (OpenAlex, Crossref, arXiv, plus 5 local corpora totaling 25 parsed full-text PDFs), independent Google Scholar/web verification of 2024–2026 journal publications and preprints, full-text inspection of the official **SCAPS-1D User Manual** (M. Burgelman, Ghent Univ.), full-text reading of **Sarker & Imtiaz (`arXiv:2611.16750v1`, 12 Nov 2026)**, direct programmatic audit of the official **Zenodo Perovskite Database CSV (`10.5281/zenodo.5837035`, 42,443 rows)**, and live queries against the **NOMAD Perovskite Solar Cell API (43,108 entries)**.

> **Evidence Tag Key Used Throughout This Report**
> - `[Full-Text Verified]` — Verified directly from the full paper PDF/HTML, the official SCAPS-1D manual, or direct code execution on the raw dataset.
> - `[Abstract/Metadata Only]` — Verified from published abstract, Crossref/OpenAlex metadata, or publisher snippet (paywalled full text not accessible).

---

## 1. Summary Correction of the Earlier PDF

The earlier 8-page PDF (*Easy-to-Read Guide: 5 Q1-Ready Research Topics on Lead-Free Perovskite Solar Cells*) assigned arbitrary numeric scores (`97/100`, `95/100`, etc.) and described several topics as having "0 competing papers" or "pure white space." **Those claims do not survive rigorous verification.**

Independent literature searches through November 2026 uncovered **important 2025–2026 direct and partial competitors** across Topics 1, 3, 4, and 5, **critical physical limitations of SCAPS-1D** affecting Topics 1 and 5, and **major data-quality gaps in the public Perovskite Database** affecting Topic 2.

### Reassessed Overview of All Five Topics

| Topic | Original Scope (PDF) | Reassessed Gap Status | Novelty (Overlap Signal) | Importance | Feasibility (SCAPS-1D + Python ML) | Evidence Confidence | Key Correction vs. Earlier PDF |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Topic 1** | Defect & $\text{Sn}^{4+}$ diagnosis via SCAPS-1D `J-V`/`C-V`/`C-f`/EIS + ML | **`Partially addressed`** *(Narrowed electronic-regime sub-gap: `Potentially open`)* | Moderate *(3 major 2026 competitors on EIS / $V_{\text{OC}}(T,\Phi)$ diagnosis)* | High | High *(only if low-f EIS is dropped!)* | High | **SCAPS-1D has NO mobile ions**; low-f Nyquist EIS in real perovskites is ion-dominated. Narrowing to `J-V(T,Φ)` + high-f `C-V` + mid/high-f `C-f` + `EQE` directly solves the exact open HTL-interface gap in Sarker & Imtiaz (Nov 2026). |
| **Topic 2** | Reducing sim-to-lab gap via Perovskite DB + SCAPS-1D physics-guided ML | **`Potentially open`** *(0 direct collisions in 714 records)* | High *(even Tanabe Nov 2026 used tabular ML only, no SCAPS priors)* | High | Medium–High *(requires stack-level baselines + 2021–2026 curation)* | High | Raw Zenodo CSV stops in **2020** (`0` post-2020 rows), lacks `Perovskite_thickness` in **59.7%** of planar Sn rows, and contains **mislabeled Pb–Sn cells** tagged `leadfree==True`. Workable ONLY via cleaned planar Sn subset + canonical stack baselines + curated 2021–2026 papers. |
| **Topic 3** | Manufacturing tolerance (`CVaR`/yield) + `PySR` symbolic equations | **`Partially addressed`** | Moderate–Low *(2026 SCAPS+ML robustness & tandem MC tolerance papers exist)* | Moderate–High | Medium *(avoid ultrathin `AgBiS2` due to missing TMM optics)* | High | Peng & Lin (2026) already used SCAPS-1D + ML Pareto robustness (CV + defect AUC); Ghobadzadeh et al. (2026) already did Monte Carlo fabrication-tolerant surrogate design. Remaining angle is narrow (`CVaR` + `PySR` equations on Sn cells). |
| **Topic 4** | Multi-spectrum / multi-lux lead-free indoor PV (`Cs2AgBiBr6`, `Cu2AgBiI6`) | **`Partially addressed`** *(Narrowed lead-free multi-lux $R_{\text{sh}}$ sub-gap: `Potentially open`)* | Moderate *(Peng & Lin 2026 did ML+SCAPS indoor screening on `CsPbI2Br`)* | Moderate–High | High *(native `.spe` & ND filter in SCAPS-1D)* | High | Must include **Auger recombination** (omitting it inflates indoor PCE by `17.5–20.8` percentage points per Peng & Lin 2026) and acknowledge 1D approximation of mesoscopic `Cu2AgBiI6`. ML value over parametric sweeps needs strong justification. |
| **Topic 5** | All-lead-free 2T monolithic tandems under diurnal spectrum & temperature | **`Potentially open`** *(0 direct collisions in 892 records)* | High on paper *(existing lead-free SCAPS+ML tandems are static STC only)* | Moderate | **Low–Medium (High Physics Risk)** | High | SCAPS-1D manual explicitly calls tandem splitting **"a Plan B"** — no coherent TMM optics, no native positive $dE_g/dT > 0$ for tin perovskites, and idealized tunnel junction. Highest risk of Q1 reviewer rejection on physical realism. |
| *Positive Control* | Standard forward `SCAPS-1D` + `XGBoost/RF` + `SHAP` on single lead-free PSC | **`Already addressed`** *(37 direct, 189 partial / 931 checked)* | Very Low | Low | High | High | Confirms `v0.3.0` reliably catches saturated topics. |

---

## 2. Detailed Topic-by-Topic Verification

---

### Topic 1: Diagnosing Tin Oxidation, Bulk Defects, and Interface Defects via SCAPS-1D Electrical Measurements and ML

- **Original Question:** Can ML trained on SCAPS-1D `J-V`, `C-V`, `C-f`, and Nyquist impedance outputs separate $\text{Sn}^{2+}\to\text{Sn}^{4+}$ self-doping from bulk and interface traps in tin PSCs?
- **Live v0.3.0 Audit Scope:** `645` deduplicated records (`25` full-text, `620` abstract/metadata-only) across OpenAlex, Crossref, arXiv, and local corpora -> `2` broad forward-paper regex hits (verified manually as non-diagnostic forward studies: `10.1186/s40712-026-00426-9` and `10.1038/s41598-026-74703-0`), `1` review background mention (`10.1038/s44296-025-00073-9`), `33` partial overlaps.
- **Independent Literature Search Finding:** **Three major 2026 direct/partial competitors** were identified outside the `"SCAPS-1D"` keyword filter because two used commercial mobile-ion drift-diffusion (`Setfos` / custom DD) and one was posted on `arXiv` 9 days before this audit.

#### Closest Competing & Related Papers

| Paper | Authors & Year | Venue & DOI / URL | Verification | What They Actually Did |
| :--- | :--- | :--- | :--- | :--- |
| *Interpretable machine learning diagnosis of degradation mechanisms in lead-free $\text{RbSn}_{0.5}\text{Ge}_{0.5}\text{I}_3$ solar cells from temperature- and illumination-dependent electrical measurements* | N. Sarker & H. Imtiaz (Nov 12, 2026) | `arXiv:2611.16750v1` ([arXiv](https://arxiv.org/abs/2611.16750)) | `[Full-Text Verified]` | Ran ~42,000 SCAPS-1D simulations of lead-free $\text{RbSn}_{0.5}\text{Ge}_{0.5}\text{I}_3$. Showed factorial grid splits inflate XGBoost $R^2$ from `0.58` (off-grid) to `0.9997` (on-grid), whereas Latin Hypercube Sampling restores `0.995`. Built a multi-label classifier diagnosing 6 degradation mechanisms from $V_{\text{OC}}(T)$ and $V_{\text{OC}}(\Phi)$ (`macro F1 = 0.938` vs. `0.687` physics rules). **Explicitly found:** (1) buried HTL-interface defects had lowest `F1 = 0.72`; (2) classifier failed on unseen multi-mechanism combinations; (3) $N_A$ self-doping was held fixed; (4) explicitly called for adding **`C-V`, admittance spectroscopy (`C-f`), or `EQE`** (Sec. 3.3, L1498–1500). |
| *Rapid Parameter Prediction in Perovskite Solar Cells via AI-Assisted Performance Analysis* | J. Diekmann, Z. Yang, N. Tokmoldin, M. Stolterfoht et al. (Mar 2026) | *ACS Energy Letters*, 11(4), 3395–3404, DOI: `10.1021/acsenergylett.6c00075` ([ACS](https://pubs.acs.org/aelccp/article/11/4/3395/5141074/Rapid-Parameter-Prediction-in-Perovskite-Solar)) | `[Abstract/Metadata Only]` | Trained Random Forests Median Leaf Value model on `>50,000` **mobile-ion drift-diffusion** EIS simulations to predict 12 device parameters (including ion densities, ion dynamics, mobilities, and recombination) with $R^2 > 0.99$; validated experimentally on Pb triple-cation PSCs. |
| *Inversion of the Impedance Response Towards Physical Parameter Extraction Using Interpretable Machine Learning* | M. Nabil, I. Grau, R. Grau-Crespo, S. Hamad & J. A. Anta (Mar 2026) | *Advanced Energy Materials*, `e06352`, DOI: `10.1002/aenm.202506352` ([Wiley/Zenodo](https://zenodo.org/records/19948788)) | `[Abstract/Metadata Only]` | Generated synthetic EIS datasets in **Setfos v5.5 (with mobile ions)** for `TiO2/MAPbI3/Spiro` and trained Gradient Boosting Regressors to infer ion densities, ion mobilities, and surface recombination velocities at open-circuit vs. short-circuit; validated on experimental EIS spectra. |
| *An Investigation into the Effect of Mobile Ions on the Steady State Performance of Perovskite Solar Cells* | Preprint (Jul 28, 2026) | `arXiv:2607.25951v1` ([arXiv](https://arxiv.org/html/2607.25951v1)) | `[Abstract/Metadata Only]` | Simulated 601 paired devices (with vs. without mobile ions), finding that in efficient devices mobile ions have a small impact on steady-state `J-V` performance, whereas low-frequency AC/EIS dynamics are strongly ion-coupled. |

#### Special Technical Checks (Topic 1)
1. **SCAPS-1D Export Verification (`scaps_manual.txt`, `[Full-Text Verified]`):** SCAPS-1D natively calculates and exports ASCII data for `I-V` (`save results.iv`), `C-V` (`save results.cv`: $V, C, G$, depletion width, apparent doping density), `C-f` (`save results.cf`, Table 6.8: $f, C, G, Z_{\text{re}}, Z_{\text{im}}, |Z|, \phi$), Admittance Spectroscopy (`AS-panel`, Table 6.9: $f, C, E_t, -\omega\,dC/d\omega, N_t$), and `EQE` (`save results.qe`).
2. **Critical Physics Warning — Why Original Low-Frequency EIS Framing Fails:** Confirmed from the SCAPS-1D manual and Sarker & Imtiaz (2026, L2120–2121): **SCAPS-1D cannot model dynamic mobile ion migration.** In real halide perovskites, low-frequency EIS (`< 1 kHz`) is dominated by mobile ion accumulation and ionic capacitance. Claiming SCAPS-1D low-frequency Nyquist semicircles diagnose real perovskite devices is physically incorrect and will draw immediate Q1 rejection (especially given Diekmann et al. 2026 and Nabil et al. 2026, who used mobile-ion solvers).
3. **Experimental Anchor Availability:** Experimental dark `C-V` (Mott–Schottky), `C-f` admittance spectroscopy, `EQE`, and XPS $\text{Sn}^{4+}$ characterizations of $\text{FASnI}_3$ and wide-gap Sn PSCs are available in published literature (e.g., thermal admittance spectroscopy of $\text{FASnI}_3$ with $\text{SnX}_2$ additives; Mott–Schottky & `C-f` analysis of surface-treated tin PSCs such as NIMS MDR open-access tin PSC manuscript).
4. **What Remains Unanswered (Corrected Sub-Gap):** Restricting strictly to the **electronic frequency/steady-state regime** — `J-V(T, Φ)` + **high-frequency Mott–Schottky `C-V` (`10–100 kHz`)** + **mid/high-frequency `C-f` admittance (`1 kHz–1 MHz`)** + **`EQE`** — to disentangle (i) $\text{Sn}^{2+}\to\text{Sn}^{4+}$ background self-doping ($N_A$), (ii) bulk deep traps, (iii) buried HTL-interface traps, and (iv) ETL-interface traps under **unseen multi-defect combinations** with **calibrated uncertainty / abstention** directly resolves the exact unanswered limitation of Sarker & Imtiaz (Nov 2026) while staying physically honest inside SCAPS-1D.
5. **Genuine ML Value:** High. Inverse parameter extraction across coupled multi-modal curves exhibits real non-uniqueness that simple 1D sweeps or linear statistics cannot resolve; modality ablation (`J-V` vs. `+C-V` vs. `+C-f` vs. `+EQE`) and uncertainty intervals directly test identifiability limits.

---

### Topic 2: Reducing the Simulation-to-Experiment Gap Using the Perovskite Database and Physics-Guided ML

- **Original Question:** Can coupling SCAPS-1D baselines with the experimental Perovskite Database via physics-guided ML explain and predict the simulation-to-experiment gap in lead-free PSCs?
- **Live v0.3.0 Audit Scope:** `714` deduplicated records (`25` full-text, `689` abstract/metadata-only) -> **`0` direct active-usage overlaps**, `0` mention-only hits, `2` partial overlaps (both missing an experimental database: `10.21203/rs.3.rs-10854613/v1` review and `10.54279/mijeec.v7i3.261848` single-material simulation).
- **Independent Literature Search Finding:** Confirmed **`Potentially open`** — even the most advanced Nov 2026 database ML benchmark (*Tanabe*, *ACS Appl. Energy Mater.* 2026) uses purely tabular process/material descriptors on the full (mostly Pb) NOMAD database without SCAPS-1D physics priors and without a lead-free sim-to-lab decomposition.

#### Closest Competing & Related Papers

| Paper | Authors & Year | Venue & DOI / URL | Verification | What They Actually Did |
| :--- | :--- | :--- | :--- | :--- |
| *Generalization-Oriented Cross-Literature Process Informatics Reveals Transferable but Context-Dependent Fabrication Signals in Perovskite Solar Cells* | K. Tanabe (Nov 10, 2026) | *ACS Applied Energy Materials*, 9(21), 14740–14750, DOI: `10.1021/acsaem.6c03199` ([ACS](https://pubs.acs.org/aaemcq/article/9/21/14740/5459766/Generalization-Oriented-Cross-Literature-Process)) | `[Abstract/Metadata Only]` *(extended publisher method snippets verified)* | Audited `48,862` NOMAD records (`40,959` provenance-controlled n-i-p/p-i-n devices from `7,275` DOIs through 2020). Proved random-row splits leak publication identity and established strict **DOI-grouped cross-validation (`GroupKFold(DOI)`)** and **rolling future-year temporal tests** as mandatory standards. Purely tabular ML on all (dominantly Pb) PSCs; **no SCAPS-1D physics priors** and **no lead-free sim-to-lab residual analysis**. |
| *An open-access database and analysis tool for perovskite solar cells based on the FAIR data principles* | T. J. Jacobsson et al. (Dec 2021 / 2022) | *Nature Energy*, 7, 107–115, DOI: `10.1038/s41560-021-00941-3`; Dataset: `10.5281/zenodo.5837035` ([Nature](https://doi.org/10.1038/s41560-021-00941-3)) | `[Full-Data Audited]` | Built the open Perovskite Database (`42,443` rows, `410` columns in Zenodo snapshot; manual literature sweep ended Feb 2020). |
| *Rationalizing Performance Losses of Wide Bandgap Perovskite Solar Cells Evident in Data from the Perovskite Database* | K. Suchan, T. Jacobsson, C. Rehermann, E. Unger (2024) | *HOPV 2024 Proceedings*, DOI: `10.29363/nanoge.hopv.2024.125` | `[Abstract/Metadata Only]` | Analyzed loss trends in wide-bandgap (primarily Pb-based) cells from the Perovskite Database; did not build SCAPS-1D physics-guided residual ML for lead-free tin cells. |

#### Special Technical Audit of the Real Perovskite Database (`[Full-Data Audited]`)

We downloaded and programmatically inspected the official Zenodo dataset (`Perovskite_database_content_all_data.csv`, 84.6 MB, `42,443` rows, `410` columns) and cross-checked live entry counts on the NOMAD API (`43,108` `PerovskiteSolarCell` entries as of `2026-11-21`):

- **Confirmed Dataset Counts:**
  - Zenodo `Perovskite_composition_leadfree == True`: **`1,066` rows** across **`233` unique DOIs** (including **`18` near-duplicate rows** sharing identical DOI, architecture, stack, and J-V outputs).
  - B-site breakdown in Zenodo (`1,066` rows): **`Sn = 647`** (`133` DOIs), **`Bi = 299`**, **`Sb = 86`**, **`Ge = 9`**, **`Other = 25`**.
  - Live NOMAD API (`elements` without `Pb`, queried `2026-11-21`): **`Sn = 642`**, **`Bi = 300`**, **`Sb = 96`**, **`Ge = 16`** — confirming that NOMAD has **not** substantially expanded its lead-free Sn archive beyond the 2020 manual extraction freeze.
  - **Planar Tin Subset (`Sn`, non-mesoporous, complete `Voc/Jsc/FF/PCE > 0` + DOI):** **`412` rows across `86` unique DOIs**, dominated by inverted `p-i-n` stacks (`74` `C60|BCP / FASnI3 / PEDOT:PSS`, `39` `C60|BCP / FAMASnI3 / PEDOT:PSS`, `21` `PCBM-60|BCP / FASnI3 / PEDOT:PSS`, etc.; **`189` planar `FASnI3` rows across `40` DOIs**, median PCE `5.50%`, p90 `7.94%`, max `10.10%`).
- **Four Critical Data-Quality Warnings Discovered (Must Be Handled Explicitly!):**
  1. **2020 Archive Freeze:** All `1,066` Zenodo lead-free entries span `2012–2020` (`2012: 2`, `2014: 21`, `2015: 30`, `2016: 115`, `2017: 294`, `2018: 275`, `2019: 303`, `2020: 26`, **`2021–2026: 0`**). Modern `13%–16%` tin PSCs are absent unless manually appended from 2021–2026 papers!
  2. **Mislabeled Pb–Sn Contamination Inside `leadfree == True`:** Inspecting top-PCE "Sn" records revealed **real database labeling errors**: e.g., DOI `10.1002/adma.201602696` (*"Stable Low-Bandgap **Pb–Sn** Binary Perovskites for Tandem Solar Cells"*, `14.35%`, entered as `MA0.75Sn0.25I3`) and `10.1002/adfm.201804427` (`17.79%`, entered as `FA0.6MA0.4Sn0.6I3`, missing `Pb0.4` on the B-site!) were falsely flagged `leadfree == True` because the `Pb` fraction was omitted during manual curation. Any rigorous study MUST enforce a **B-site stoichiometry check** (`sum(B_coefficients) ≈ 1.0`) plus DOI title audit!
  3. **Severe Missing Thickness & Bandgap Metadata:** Within the `412` planar Sn J-V devices: `Perovskite_deposition_procedure` (`100%`), `Perovskite_deposition_solvents` (`100%`), `Cell_area_measured` (`98.1%`), annealing temperature (`86.2%`), and additives (`60.7%`) are well populated, **BUT** `Perovskite_thickness` is present in only **`166 / 412` (`40.3%`)**, `Perovskite_band_gap` in **`164 / 412` (`39.8%`)**, `HTL_thickness_list` in **`78 / 412` (`18.9%`)**, and numeric single-value `ETL_thickness` in **`38 / 412` (`9.2%`)**.
  4. **Mesoporous Dominance in Full Lead-Free Set:** Across all `1,066` lead-free rows, `TiO2-c | TiO2-mp` (`390` rows, `36.6%`) is the single largest ETL — a 3D mesoporous scaffold poorly approximated by 1D SCAPS-1D. Filtering strictly to **planar Sn architectures (`n = 412` before Pb-audit cleaning)** aligns the dataset cleanly with 1D SCAPS-1D physics!
- **What Remains Unanswered & Why Redesign Makes It Strong:** You **cannot** build 412 custom row-by-row SCAPS files when 60–81% of layer thicknesses are missing. Instead, building **~15–20 canonical stack-level SCAPS-1D baselines** (ideal radiative + nominal published baseline + thickness/doping sensitivity envelope) for the dominant planar Sn stacks, cleaning out mislabeled Pb–Sn entries, and manually curating **~60–100 well-documented 2021–2026 planar Sn devices** creates a clean, modern, falsifiable **physics-guided residual ($\Delta$-learning)** benchmark evaluated under strict **`GroupKFold(DOI)`** and **temporal (train $\le 2020$, test $2021\text{–}2026$)** splits.
- **Genuine ML Value:** High. SCAPS-1D captures 1D band offsets, optical absorption, and ideal transport limits, whereas ML captures processing/chemical effects (additives like $\text{SnF}_2$/$\text{EDAI}_2$, antisolvents, annealing) that drift-diffusion equations cannot parameterize.

---

### Topic 3: Fabrication-Tolerant Process-Window Optimization & Symbolic Regression

- **Original Question:** Can robust optimization (`CVaR`/yield) and symbolic regression (`PySR`) identify fabrication-tolerant operating windows in lead-free PSCs (`FASnI3`, `AgBiS2`, `CsSn0.5Ge0.5I3`)?
- **Live v0.3.0 Audit Scope:** `780` deduplicated records (`25` full-text, `755` abstract/metadata-only) -> `0` direct 4-axis hits, `60` partial overlaps (`SCAPS-1D` + lead-free + ML, missing robust/tolerance axis).
- **Independent Literature Search Finding:** Downgraded to **`Partially addressed`** because two major 2026 papers already demonstrated fabrication-tolerance/process-robustness surrogate optimization in SCAPS-1D and perovskite tandems.

#### Closest Competing & Related Papers

| Paper | Authors & Year | Venue & DOI / URL | Verification | What They Actually Did |
| :--- | :--- | :--- | :--- | :--- |
| *Transport-Layer Screening for Indoor $\text{CsPbI}_2\text{Br}$ Perovskite Solar Cells via Machine-Learning-Augmented SCAPS-1D Simulation* | C.-H. Peng & Y.-C. Lin (Aug/Oct 2026) | *Journal of Electronic Materials*, DOI: `10.1007/s11664-026-13067-7` ([ResearchGate](https://www.researchgate.net/publication/411228280_Transport-Layer_Screening_for_Indoor_CsPbI2Br_Perovskite_Solar_Cells_via_Machine-Learning-Augmented_SCAPS-1D_Simulation)) | `[Abstract/Metadata Only]` | **Directly performed multi-objective Pareto screening across PCE, defect-tolerance area under the curve (AUC), and process-robustness coefficient of variation (CV)** in SCAPS-1D + ML (on Pb-based `CsPbI2Br`). |
| *Beyond Exact Current Matching: Fabrication-Tolerant Design of All-Perovskite Tandem Solar Cells via Surrogate Modeling and Diode-Based $J$–$V$ Reconstruction* | M. Ghobadzadeh, H. Yarandi, M. Shahrostami & A. Haji Zeynali Biyoki (2026) | *Solar RRL*, DOI: `10.1002/solr.70434` ([Wiley](https://doi.org/10.1002/solr.70434)) | `[Abstract/Metadata Only]` | Compared nominal optima vs. **Monte Carlo fabrication-tolerant surrogate optimization** under realistic thickness variations + SHAP. |
| *PerovskiteOpt-AI: A Machine Learning-Driven Multi-Parameter Optimization Framework for Lead-Free Perovskite Solar Cell Device Architecture Using SCAPS-1D Simulation and Gaussian Process Surrogate Modeling* | M. S. Alshaikh (May 5, 2026) | *Crystals*, 16(5), 310, DOI: `10.3390/cryst16050310` ([MDPI](https://doi.org/10.3390/cryst16050310)) | `[Abstract/Metadata Only]` | Trained Gaussian Process surrogates + Bayesian Optimization on 12,000 SCAPS-1D simulations of lead-free $\text{CsSnI}_3$. |

#### Special Technical Checks (Topic 3)
1. **Physics Warning on Ultrathin `AgBiS2`:** High-efficiency `AgBiS2` nanocrystal solar cells (30–35 nm thick) rely heavily on **coherent thin-film optical interference (Transfer Matrix Method, TMM)**. Standard SCAPS-1D Beer–Lambert optics cannot model coherent cavity interference accurately unless an external TMM optical generation profile $G(x)$ is imported.
2. **Remaining Narrow Sub-Gap:** Extending process-robustness optimization specifically to **correlated coating + $\text{Sn}^{4+}$ doping + band-offset tolerances** via **tail-risk metrics (`CVaR` / manufacturing pass-rate)** and **symbolic regression (`PySR`)** for closed-form S-kink/yield boundaries on planar `FASnI3` remains open, **but** reviewers will view it as an incremental extension of Peng & Lin (2026) and Ghobadzadeh et al. (2026) unless tied tightly to experimentally measured fabrication variance distributions.

---

### Topic 4: Spectrum- and Illuminance-Agnostic Lead-Free Indoor Photovoltaics (IPV)

- **Original Question:** How do optimal architectures, band alignments, and shunt-resistance thresholds for RoHS-compliant lead-free indoor absorbers (`Cs2AgBiBr6`, `Cu2AgBiI6`) shift across indoor light spectra (2700K/6500K WLED, fluorescent, halogen) and dim-to-bright illuminance (`50–1000 lux`)?
- **Live v0.3.0 Audit Scope:** `842` deduplicated records (`25` full-text, `817` abstract/metadata-only) -> `1` broad regex hit (false-positive forward paper `10.1186/s40712-026-00426-9`), `1` background mention (`10.1038/s44296-025-00073-9`), `63` partial overlaps.
- **Independent Literature Search Finding:** Downgraded to **`Partially addressed`** because ML-augmented SCAPS-1D indoor screening was published in 2026 on `CsPbI2Br` (*Peng & Lin*, 2026) and experimental tabular ML for indoor PSCs was published in 2024 (*Mishra et al.*, 2024).

#### Closest Competing & Related Papers

| Paper | Authors & Year | Venue & DOI / URL | Verification | What They Actually Did |
| :--- | :--- | :--- | :--- | :--- |
| *Transport-Layer Screening for Indoor $\text{CsPbI}_2\text{Br}$ Perovskite Solar Cells via Machine-Learning-Augmented SCAPS-1D Simulation* | C.-H. Peng & Y.-C. Lin (2026) | *Journal of Electronic Materials*, DOI: `10.1007/s11664-026-13067-7` | `[Abstract/Metadata Only]` | ML-augmented SCAPS-1D transport-layer screening under cool-white indoor illumination. **Crucial physics warning:** omitting Auger recombination (`Cn = Cp = 1.5e-28 cm^6/s`) inflated simulated indoor PCE by **17.5–20.8 percentage points** (`34.07%` dropping to `13.6–16.9%`!). |
| *Machine Learning Guided Strategies to Develop High Efficiency Indoor Perovskite Solar Cells* | S. Mishra, S. B. Gaikwad & T. Singh (2024) | *Advanced Theory and Simulations*, DOI: `10.1002/adts.202301193` ([Wiley](https://doi.org/10.1002/adts.202301193)) | `[Abstract/Metadata Only]` | Trained tabular ML (`XGBoost`/trees + SHAP) on experimental indoor PSC data across light sources and intensities (predominantly Pb-based; no SCAPS-1D). |
| *Perovskite-inspired $\text{Cu}_2\text{AgBiI}_6$ for mesoscopic indoor photovoltaics under realistic low-light intensity conditions* | G. K. Grandhi, S. Toikkonen, B. Al-Anesi, V. Pecunia & P. Vivo (2023) | *Sustainable Energy & Fuels*, 7(1), 66–73, DOI: `10.1039/d2se00995a` ([RSC](https://doi.org/10.1039/d2se00995a)) | `[Abstract/Metadata Only]` | Strong experimental lead-free IPV anchor: `5.52%` at `1000 lux`, `4.64%` at `200 lux`, and $V_{\text{OC}} = 0.38\text{ V}$ at `50 lux` using `~200 nm` `mp-TiO2` (Sb-alloyed CABI reached `9.53%` at `1000 lux`). |
| *Underexplored Dimensions of Emerging Indoor Photovoltaics* | G. K. Grandhi, B. Damien, Z. Skafi, K. Sasitharan et al. (2026) | *ACS Energy Letters*, DOI: `10.1021/acsenergylett.5c03760` ([ACS](https://doi.org/10.1021/acsenergylett.5c03760)) | `[Abstract/Metadata Only]` | Perspective emphasizing dim-light (`50–200 lux`), multi-spectrum indoor operation, and RoHS lead-free requirements as underexplored research dimensions. |

#### Special Technical Checks (Topic 4)
1. **SCAPS-1D Indoor Spectrum Capability (`scaps_manual.txt` L2579–2606, `[Full-Text Verified]`):** SCAPS-1D natively accepts custom ASCII `.spe` spectrum files (up to `2,500` wavelengths, 2 columns: $\lambda$ in `nm` and incident power $P\,d\lambda$ in $\text{W/m}^2$) AND built-in neutral-density (ND) attenuation (`T = 100% * 10^(-ND)`) for exact lux scaling (`50–1000 lux`).
2. **Physics & ML Reality Checks:**
   - Must include **radiative + Auger recombination** and realistic **shunt resistance $R_{\text{sh}}$** (`10^3–10^6` $\Omega\cdot\text{cm}^2$) — otherwise low-light SCAPS-1D efficiencies become severely inflated (`>30–40%` unrealistically).
   - Best experimental `Cu2AgBiI6` devices use **3D mesoscopic `mp-TiO2`** (not planar 1D) and suffer from carrier self-trapping (STE), which SCAPS-1D does not simulate directly.
   - **ML necessity warning:** For a single absorber across 4 lamps and 5 lux levels, a clean deterministic SCAPS-1D parametric map already answers most questions unless ML is specifically used for multi-spectrum/multi-lux Pareto design or critical $R_{\text{sh}}(\text{lux}, N_t)$ failure-boundary classification across many ETL/HTL combinations.

---

### Topic 5: All-Lead-Free 2T Monolithic Tandems Under Diurnal Spectral and Thermal Variation

- **Original Question:** How do diurnal air-mass spectral shifts and temperature changes degrade current matching in all-lead-free 2T tandems compared to static AM1.5G STC designs, and can ML surrogates optimize annual energy yield?
- **Live v0.3.0 Audit Scope:** `892` deduplicated records (`25` full-text, `867` abstract/metadata-only) -> **`0` direct overlaps**, `1` background mention (`10.1038/s44296-025-00073-9`), `4` partial overlaps (existing SCAPS-1D + ML lead-free tandems study static AM1.5G STC only).

#### Closest Competing & Related Papers

| Paper | Authors & Year | Venue & DOI / URL | Verification | What They Actually Did |
| :--- | :--- | :--- | :--- | :--- |
| *Lead-Free, Sn-Based All-Perovskite Tandem Solar Cells with an Efficiency Over 15%* | S. Yoon, J. Ryu, S. Cho, H. D. Kim et al. (Mar 2025) | *Small*, DOI: `10.1002/smll.202501876` ([Wiley](https://doi.org/10.1002/smll.202501876)) | `[Abstract/Metadata Only]` | Experimental demonstration of an all-lead-free Sn-based all-perovskite tandem exceeding `15%` PCE, confirming experimental relevance (wide-gap Sn top cell crystallization/voltage loss remains difficult). |
| *Lead-Free Perovskite Tandem Solar Cells with Wide Bandgap Tin Perovskite and CIGS* | H. Bì, Z. Zhang, T. Kitamura, G. Kapil et al. (Apr 2025) | *ACS Energy Letters*, DOI: `10.1021/acsenergylett.5c00163` ([ACS](https://doi.org/10.1021/acsenergylett.5c00163)) | `[Abstract/Metadata Only]` | Fabricated a `14.51%` forward-scan (`12.39%` reverse) lead-free WBG-Sn / CIGS tandem solar cell. |
| *Design strategies for heterojunction silicon/$\text{CsSnBr}_3$ lead-free tandem solar cells using machine learning and SCAPS-1D* | V. Leeladevi, P. Kuchhal, D. De et al. (2025) | *Results in Engineering*, DOI: `10.1016/j.rineng.2025.107312` ([Elsevier](https://doi.org/10.1016/j.rineng.2025.107312)) | `[Abstract/Metadata Only]` | Static AM1.5G STC current-matching optimization via SCAPS-1D + ML (no diurnal/thermal yield). |
| *Design of lead-free triple-absorber perovskite/ACIGS 2T tandem solar cell: Machine learning and SCAPS-1D approach* | K. Uddin (2026) | *Zenodo / J. Phys. Chem. Solids*, DOI: `10.5281/zenodo.18760051` | `[Abstract/Metadata Only]` | Static AM1.5G STC SCAPS-1D + ML tandem modeling (no diurnal/thermal yield). |

#### Special Technical Checks (Topic 5 — Severe SCAPS-1D Limitations!)
Direct inspection of **Chapter 11 of the SCAPS-1D User Manual (`[Full-Text Verified]`)** reveals four major physics limitations:
1. **Explicit "Plan B" Warning:** Prof. Burgelman states (Section 11.11, p. 149): *"SCAPS cannot handle multi-junction structures directly, even not tandem structures... [the split-cell script] still looks very much as a Plan B… and actually it is one."*
2. **No Coherent Thin-Film Optics (TMM):** Optical filtering uses Beer–Lambert transmission (`T = exp(-alpha * d)`), omitting Fabry–Pérot cavity interference and parasitic reflections at recombination layers that strongly alter real tandem current matching.
3. **No Native Anomalous Positive $dE_g/dT > 0$:** Unlike Si/GaAs, halide perovskites widen their bandgap with increasing temperature ($dE_g/dT > 0$). Standard SCAPS-1D keeps $E_g$ constant across temperature unless the user manually rewrites $E_g(T)$ and absorption edge $\alpha(\lambda, T)$ at every temperature step.
4. **Idealized Tunnel Recombination Junction (TRJ):** Series voltage addition $V_{\text{2T}}(J) = V_{\text{top}}(J) + V_{\text{bot}}(J)$ ignores electrical/optical losses at the recombination layer unless modeled heuristically.

---

## 3. Separation of Confirmed Facts vs. Interpretations

### Confirmed Facts
- Our `v0.3.0` multi-source overlap audit checked **645–931** deduplicated records per topic (`2026-11-21T23:39:56Z`) and cleanly detected **37 direct overlaps** for the saturated control topic.
- Direct 2026 competitors exist for EIS/diagnostic ML (**Diekmann et al. 2026**, **Nabil et al. 2026**, **Sarker & Imtiaz Nov 2026**), SCAPS-1D indoor + robustness Pareto screening (**Peng & Lin 2026**), and fabrication-tolerant surrogate design (**Ghobadzadeh et al. 2026**).
- The official Zenodo Perovskite Database CSV (`10.5281/zenodo.5837035`) contains `42,443` total rows, `1,066` `leadfree==True` rows (`2012–2020`, `0` after 2020), `412` planar Sn J-V+DOI rows (`86` DOIs), `59.7%` missing absorber thickness in planar Sn, `18` near-duplicates, and confirmed mislabeled Pb–Sn entries (`10.1002/adma.201602696`, `10.1002/adfm.201804427`).
- SCAPS-1D natively exports ASCII `I-V`, `C-V`, `C-f` (`Z.re, Z.im, C, G`), and `EQE`, natively supports custom `.spe` indoor spectra and ND filters, does **not** simulate mobile ions, and explicitly treats tandem splitting as an approximate "Plan B."

### Interpretations & Strategic Implications
- **None of the five topics is "100% novel" or "guaranteed Q1."** Every viable direction requires sharp scoping, honest handling of SCAPS-1D's physical boundaries, and rigorous leakage-free validation.
- **Topic 2 (redesigned around cleaned planar Sn stacks + canonical SCAPS-1D physics priors + curated 2021–2026 papers)** and **Topic 1 (corrected to the electronic-regime multi-modal `J-V(T,Φ)` + high-f `C-V` + mid/high-f `C-f` + `EQE` gap)** emerge as clearly stronger than Topics 3, 4, and 5 for Q1 journal competitiveness — with distinct trade-offs evaluated directly in **Report 3**.
