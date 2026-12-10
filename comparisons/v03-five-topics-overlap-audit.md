# Evidence-Grounded Literature Overlap & Gap-Status Audit

> **Search Date (UTC):** `2026-11-21T23:39:56Z` | **Profile:** `photovoltaics` | **Sources:** `openalex, arxiv, crossref` | **Filters:** `years=2019..*` | **Cached Topics:** `lf-scaps-ml-core`, `lf-sn-ge-chalcogenide`, `lf-tandem-indoor-bifacial`, `psc-spectroscopy-diagnostics`, `pv-inverse-bayesian-multifidelity`
> **Methodological Note:** This tool does NOT assign arbitrary numeric novelty scores (e.g., 97/100) and never claims a topic is "100% novel" or "guaranteed Q1". Each candidate is classified strictly as `Already addressed`, `Partially addressed`, `Potentially open`, or `Unverified` with Novelty, Importance, Feasibility, and Evidence Confidence evaluated separately.

## Summary Matrix

| ID | Status | Evidence Confidence | Direct Overlaps (Used) | Mention-Only Hits | Partial Overlaps (N-1/N) | Checked (Full / Abs) | Candidate Topic |
| --- | --- | --- | ---: | ---: | ---: | --- | --- |
| `TOPIC-2` | **Potentially open** | `high` | **0** | 0 | 2 | 714 (25 / 689) | Reducing the simulation-to-experiment gap in lead-free PSCs by coupling the experimental Perovskite Database with SCAPS-1D physics-guided ML |
| `TOPIC-5` | **Potentially open** | `high` | **0** | 1 | 4 | 892 (25 / 867) | Optimizing all-lead-free 2T monolithic tandem solar cells under diurnal spectral and thermal variation using SCAPS-1D and ML |
| `TOPIC-3` | **Partially addressed** | `high` | **0** | 0 | 60 | 780 (25 / 755) | Fabrication-tolerant robust process-window optimization and symbolic design equations for lead-free PSCs using SCAPS-1D and ML |
| `TOPIC-4` | **Partially addressed** | `high` | **1** | 1 | 63 | 842 (25 / 817) | Spectrum- and illuminance-agnostic design of RoHS-compliant lead-free indoor photovoltaics using SCAPS-1D and ML |
| `TOPIC-1` | **Partially addressed** | `high` | **2** | 1 | 33 | 645 (25 / 620) | Identifying tin oxidation (self-doping), bulk defects, and interface defects in lead-free tin PSCs via SCAPS-1D AC+DC spectroscopy and ML |
| `CONTROL-SATURATED` | **Already addressed** | `high` | **37** | 0 | 189 | 931 (25 / 906) | [CONTROL] Standard SCAPS-1D forward parameter sweep + XGBoost/RF + SHAP on single-junction lead-free PSC |

## `TOPIC-2` Reducing the simulation-to-experiment gap in lead-free PSCs by coupling the experimental Perovskite Database with SCAPS-1D physics-guided ML

- **Research Question:** Does fusing calibrated SCAPS-1D physics features with the open experimental Perovskite Database via residual/multi-fidelity ML improve out-of-DOI prediction and explain lab-vs-simulation loss mechanisms for lead-free PSCs?
- **Gap Classification:** **`Potentially open`**
- **1. Novelty (Overlap Signal):** 0 direct active-usage overlaps detected across 714 deduplicated records (2 partial overlap(s) covering N-1/N axes). Absence in checked sources is encouraging but NOT proof of global novelty.
- **2. Importance:** Unassessed automatically (requires domain researcher judgment)
- **3. Feasibility:** Unassessed automatically (requires tool, parameter, and data verification)
- **4. Evidence Confidence:** `high` — Broad multi-source pool (714 papers). 25/714 checked records include parsed full text.
- **How Proposed Work Differs:** Requires manual comparison against closest partial/direct overlaps listed below.

### Confirmed Facts (Search Scope & Counts)
- Checked 714 deduplicated records (25 full-text, 689 abstract/metadata-only).
- Direct N/N active-usage matches: 0; background-mention-only matches: 0; (N-1)/N partial overlaps: 2.
- Per-axis active-usage counts: Simulator=298, Experimental DB=5, Hybrid/Multi-Fidelity ML=30, Lead-Free PSC=250.
- **Queries Executed:** `Perovskite Database SCAPS-1D machine learning lead-free`; `simulation-to-experiment gap drift-diffusion perovskite database machine learning`; `multi-fidelity delta learning SCAPS experimental perovskite solar cell`; `Perovskite Database lead-free machine learning GroupKFold DOI`; `scaps-1d perovskite database multi-fidelity lead-free`
- **Sources Succeeded:** arxiv, crossref, openalex | **Sources Failed:** none
- **Venues of Closest Overlapping Papers:** Maejo International Journal of Energy and Environmental Communication (1), Research Square (1)

### Interpretations, Unanswered Questions & Evidence Limitations
- Keyword/synonym matching over free academic indices cannot guarantee global novelty; relevant papers may exist behind paywalls, under different terminology, or in recent unindexed preprints.
- Most checked records (689/714) are abstract/metadata-only; methods or sub-experiments described only in main text or supplementary information may not appear.
- Most frequent missing element among closest neighbors is 'Experimental DB' (2/2 partial overlaps).
- *What remains to verify:* Verify from full texts of the top 2 partial-overlap papers whether the missing component is truly absent or simply omitted from abstracts.

### Closest Direct Overlaps: **0** active-usage N/N matches found in 714 checked records

### Closest Partial Overlaps (2 paper(s) matching 3/4 axes)
- **Integrating Density Functional Theory, Machine Learning, and Device Simulation for Perovskite Photovoltaics: A Review** (Sameer Pandey, 2026 — *Research Square*) | DOI: `10.21203/rs.3.rs-10854613/v1` | [Source](https://doi.org/10.21203/rs.3.rs-10854613/v1) [`abstract_only`] *(Missing axis: `Experimental DB`)*
  - *What this paper did:* We discuss how to transform first-principles atomistic parameters such as band edge alignments, dielectric constants and effective masses into meaningful device parameters without physical oversimplification.
- **A hybrid machine learning and SCAPS 1D expedition for optimization of lead-free BeSiP₂ perovskite solar cells** (Qasim Ali, Umar Farooq Ali, Tanzeela Asghar et al., 2025 — *Maejo International Journal of Energy and Environmental Communication*) | DOI: `10.54279/mijeec.v7i3.261848` | [Source](https://ph02.tci-thaijo.org/index.php/MIJEEC/article/view/261848) [`full_text`] *(Missing axis: `Experimental DB`)*
  - *What this paper did:* In this study, a comprehensive physics-data hybrid framework is developed to investigate the FTO/NiO/BeSiP₂/TiO₂/C-Cu solar cell, integrating SCAPS-1D simulations with machine learning (ML) based prediction and...

## `TOPIC-5` Optimizing all-lead-free 2T monolithic tandem solar cells under diurnal spectral and thermal variation using SCAPS-1D and ML

- **Research Question:** How severely do diurnal air-mass spectral shifts and operating temperature variations degrade current matching in all-lead-free 2T tandems compared to static AM1.5G STC designs, and can ML surrogates optimize annual energy yield?
- **Gap Classification:** **`Potentially open`**
- **1. Novelty (Overlap Signal):** 0 direct active-usage overlaps detected across 892 deduplicated records (1 background-mention-only hit(s) excluded; 4 partial overlap(s) covering N-1/N axes). Absence in checked sources is encouraging but NOT proof of global novelty.
- **2. Importance:** Unassessed automatically (requires domain researcher judgment)
- **3. Feasibility:** Unassessed automatically (requires tool, parameter, and data verification)
- **4. Evidence Confidence:** `high` — Broad multi-source pool (892 papers). 25/892 checked records include parsed full text.
- **How Proposed Work Differs:** Requires manual comparison against closest partial/direct overlaps listed below.

### Confirmed Facts (Search Scope & Counts)
- Checked 892 deduplicated records (25 full-text, 867 abstract/metadata-only).
- Direct N/N active-usage matches: 0; background-mention-only matches: 1; (N-1)/N partial overlaps: 4.
- Per-axis active-usage counts: Simulator=331, Lead-Free 2T Tandem=31, Diurnal / Spectral / Annual Yield=11, ML Surrogate / Pareto=329.
- **Queries Executed:** `SCAPS-1D lead-free tandem annual energy yield spectral mismatch machine learning`; `2T perovskite tandem diurnal air mass temperature current matching SCAPS machine learning`; `all-perovskite tandem energy yield machine learning optimization`; `lead-free perovskite tandem SCAPS-1D machine learning`; `scaps-1d lead-free tandem diurnal machine learning`
- **Sources Succeeded:** arxiv, crossref, openalex | **Sources Failed:** none
- **Venues of Closest Overlapping Papers:** Journal of Materials Science Materials in Engineering (1), Zenodo (CERN European Organization for Nuclear Research) (1), Results in Engineering (1)

### Interpretations, Unanswered Questions & Evidence Limitations
- Keyword/synonym matching over free academic indices cannot guarantee global novelty; relevant papers may exist behind paywalls, under different terminology, or in recent unindexed preprints.
- Most checked records (867/892) are abstract/metadata-only; methods or sub-experiments described only in main text or supplementary information may not appear.
- 1 paper(s) matched all axes only via background/introduction mentions and were separated from direct collisions; manually verify them if unsure.
- Most frequent missing element among closest neighbors is 'Diurnal / Spectral / Annual Yield' (3/4 partial overlaps).
- *What remains to verify:* Verify from full texts of the top 4 partial-overlap papers whether the missing component is truly absent or simply omitted from abstracts.

### Closest Direct Overlaps: **0** active-usage N/N matches found in 892 checked records

### Background-Mention-Only Hits (1 paper(s) — NOT counted as direct usage collisions)
- **Advancement of technology towards developing perovskite-based solar cells for renewable energy harvesting and energy transformation applications** (Mohammed-Ibrahim Jamesh, Haihang Tong, Minshu Du et al., 2025 — *npj Materials Sustainability*) | DOI: `10.1038/s44296-025-00073-9` | [Source](https://doi.org/10.1038/s44296-025-00073-9) [`full_text`] *(Mentioned in background only: `Simulator`)*
  - *What this paper did:* This review comprehensively examines the latest strategies for developing high-performance perovskite solar cells (PSCs) including lead-free PSCs, lead-based PSCs (covering power-conversion-efficiencies (PCEs)...

### Closest Partial Overlaps (4 paper(s) matching 3/4 axes)
- **Machine learning–guided SCAPS-1D design of lead-free CH₃NH₃SnI₃ perovskite solar cells with 40.17% simulated PCE** (Md Arifur Rahman, Mohammad Jahangir Alam, 2026 — *Journal of Materials Science Materials in Engineering*) | DOI: `10.1186/s40712-026-00426-9` | [Source](https://doi.org/10.1186/s40712-026-00426-9) [`full_text`] *(Missing axis: `Lead-Free 2T Tandem`)*
  - *What this paper did:* We integrate large-scale SCAPS-1D simulation with machine learning (ML) to co-optimize hole-transport layers (HTLs) and absorber engineering in lead-free perovskite solar cells.
- **Design of lead-free triple-absorber perovskite/ACIGS 2T tandem solar cell: Machine learning and SCAPS-1D approach** (Kashfi Uddin, 2026 — *Zenodo (CERN European Organization for Nuclear Research)*) | DOI: `10.5281/zenodo.18760051` | [Source](https://doi.org/10.5281/zenodo.18760051) [`abstract_only`] *(Missing axis: `Diurnal / Spectral / Annual Yield`)*
  - *What this paper did:* It contains all the necessary and supporting data used to publish the journal paper : Journal of Physics and Chemistry of Solids (Q1, Scopus indexed, CiteScore: 9.2, Impact Factor: 4.9, Acceptance Rate: 18%...
- **Machine Learning Assisted Optimization of Lead-Free Dual Perovskite (Cs2SnBr6 and RbGeBr3) / ACIGS Tandem Solar Cells Using SCAPS-1D Simulation** (Kashfi Uddin, Khondaker Nizam, Rakib Sourav, 2026) | DOI: `10.1364/opticaopen.34729989.v1` | [Source](https://doi.org/10.1364/opticaopen.34729989.v1) [`abstract_only`] *(Missing axis: `Diurnal / Spectral / Annual Yield`)*
  - *What this paper did:* This Study focuses on the design, simulation, and performance prediction of a novel photovoltaic device using SCAPS-1D combined with machine learning techniques.
- **Design strategies for heterojunction silicon/CsSnBr3 lead-free tandem solar cells using machine learning and SCAPS-1D** (Velpuri Leeladevi, Piyush Kuchhal, Debasis De et al., 2025 — *Results in Engineering*) | DOI: `10.1016/j.rineng.2025.107312` | [Source](https://doi.org/10.1016/j.rineng.2025.107312) [`abstract_only`] *(Missing axis: `Diurnal / Spectral / Annual Yield`)*
  - *What this paper did:* This study focuses on enhancing CsSnBr 3 -based perovskite solar cells as the top cell in a tandem configuration, aiming to achieve efficient current matching and maximize power conversion efficiency.

## `TOPIC-3` Fabrication-tolerant robust process-window optimization and symbolic design equations for lead-free PSCs using SCAPS-1D and ML

- **Research Question:** How much manufacturing yield is lost at conventional knife-edge SCAPS-1D optima under realistic coating/doping tolerances, and can robust optimization (CVaR/yield) plus symbolic regression (PySR/SISSO) uncover compact process-window design rules?
- **Gap Classification:** **`Partially addressed`**
- **1. Novelty (Overlap Signal):** 0 exact N/N active-usage collisions in 780 records but 60 close partial neighbor(s) cover (N-1)/N axes. Carefully verify whether remaining distinction is scientifically substantial.
- **2. Importance:** Unassessed automatically (requires domain researcher judgment)
- **3. Feasibility:** Unassessed automatically (requires tool, parameter, and data verification)
- **4. Evidence Confidence:** `high` — Broad multi-source pool (780 papers). 25/780 checked records include parsed full text.
- **How Proposed Work Differs:** Requires manual comparison against closest partial/direct overlaps listed below.

### Confirmed Facts (Search Scope & Counts)
- Checked 780 deduplicated records (25 full-text, 755 abstract/metadata-only).
- Direct N/N active-usage matches: 0; background-mention-only matches: 0; (N-1)/N partial overlaps: 60.
- Per-axis active-usage counts: Simulator=309, Lead-Free Absorber=253, Robust/Tolerance Optimization=21, ML / Symbolic Regression=300.
- **Queries Executed:** `SCAPS-1D fabrication tolerance manufacturing yield robust optimization machine learning perovskite`; `SCAPS-1D symbolic regression PySR SISSO perovskite solar cell`; `process window optimization uncertainty quantification perovskite solar cell machine learning`; `lead-free perovskite CVaR robust optimization SCAPS`; `scaps-1d lead-free fabrication tolerance symbolic regression`
- **Sources Succeeded:** arxiv, crossref, openalex | **Sources Failed:** none
- **Venues of Closest Overlapping Papers:** Scientific Reports (4), Research Square (3), Solar Energy Materials and Solar Cells (2), Next Materials (2), Discover Electronics (2), Zenodo (CERN European Organization for Nuclear Research) (2)

### Interpretations, Unanswered Questions & Evidence Limitations
- Keyword/synonym matching over free academic indices cannot guarantee global novelty; relevant papers may exist behind paywalls, under different terminology, or in recent unindexed preprints.
- Most checked records (755/780) are abstract/metadata-only; methods or sub-experiments described only in main text or supplementary information may not appear.
- Most frequent missing element among closest neighbors is 'Robust/Tolerance Optimization' (60/60 partial overlaps).
- *What remains to verify:* Verify from full texts of the top 5 partial-overlap papers whether the missing component is truly absent or simply omitted from abstracts.

### Closest Direct Overlaps: **0** active-usage N/N matches found in 780 checked records

### Closest Partial Overlaps (60 paper(s) matching 3/4 axes)
- **SCAPS-1D and machine learning-assisted optimization of lead-free Cs3Bi2I9-based perovskite solar cells** (Md. Kamrul Hasan, Mohammad Ruhul Amin Bhuiyan, Hayati Mamur et al., 2026 — *Physica B Condensed Matter*) | DOI: `10.1016/j.physb.2026.418696` | [Source](https://doi.org/10.1016/j.physb.2026.418696) [`abstract_only`] *(Missing axis: `Robust/Tolerance Optimization`)*
  - *What this paper did:* Title-only metadata record (no abstract/full text retrieved from openalex).
- **Design and optimization of lead-free double perovskite solar cells using SCAPS-1D and machine learning approach** (Md Amanullah Saifee, Javid Ali, Mohd. Shahid Khan, 2026 — *MRS Communications*) | DOI: `10.1557/s43579-026-00997-w` | [Source](https://doi.org/10.1557/s43579-026-00997-w) [`abstract_only`] *(Missing axis: `Robust/Tolerance Optimization`)*
  - *What this paper did:* Title-only metadata record (no abstract/full text retrieved from openalex).
- **Evaluating the performances of lead-free KSn0.5Ge0.5I3 perovskite solar cell using SCAPS-1D and machine learning approaches** (Md. Al Amin, Md Farhad Hossain, Most. Marzia Khatun et al., 2026 — *Solar Energy Materials and Solar Cells*) | DOI: `10.1016/j.solmat.2026.114692` | [Source](https://doi.org/10.1016/j.solmat.2026.114692) [`abstract_only`] *(Missing axis: `Robust/Tolerance Optimization`)*
  - *What this paper did:* Title-only metadata record (no abstract/full text retrieved from openalex).
- **Machine learning–guided SCAPS-1D design of lead-free CH₃NH₃SnI₃ perovskite solar cells with 40.17% simulated PCE** (Md Arifur Rahman, Mohammad Jahangir Alam, 2026 — *Journal of Materials Science Materials in Engineering*) | DOI: `10.1186/s40712-026-00426-9` | [Source](https://doi.org/10.1186/s40712-026-00426-9) [`full_text`] *(Missing axis: `Robust/Tolerance Optimization`)*
  - *What this paper did:* We integrate large-scale SCAPS-1D simulation with machine learning (ML) to co-optimize hole-transport layers (HTLs) and absorber engineering in lead-free perovskite solar cells.
- **Efficiency enhancement of lead-free CH3NH3SnI3 perovskite solar cells using SCAPS-1D simulation and machine learning optimization** (Md  Nurnabe Sagor, Rayhan Miah, Shahariar Emon et al., 2026 — *Next Materials*) | DOI: `10.1016/j.nxmate.2026.103267` | [Source](https://doi.org/10.1016/j.nxmate.2026.103267) [`abstract_only`] *(Missing axis: `Robust/Tolerance Optimization`)*
  - *What this paper did:* Developing efficient, non-toxic perovskite solar cells (PSCs) is vital for sustainable photovoltaics (PVs), yet most lead (Pb)-free materials still fall short of Pb-based performance.
- **SCAPS-1D simulation and machine learning prediction of photovoltaic performance in K2AgSbCl6 lead-free double perovskite solar cells** (Rupashree Dutta, Anwita Rudravaram, Arvini Sanjana et al., 2026 — *Next Materials*) | DOI: `10.1016/j.nxmate.2026.103797` | [Source](https://doi.org/10.1016/j.nxmate.2026.103797) [`abstract_only`] *(Missing axis: `Robust/Tolerance Optimization`)*
  - *What this paper did:* In this study, the non-toxic, lead-free double perovskite K 2 AgSbCl 6 is investigated as an efficient photovoltaic absorber through an integrated framework combining SCAPS-1D device simulations and machine learning...
- **SCAPS-1D and explainable machine learning framework for performance optimization of lead-free Cs2AgInBr6 double perovskite solar cells** (Rupashree Dutta, Deepika Mishra, Dayanand Ray et al., 2026 — *Discover Sustainability*) | DOI: `10.1007/s43621-026-04206-5` | [Source](https://doi.org/10.1007/s43621-026-04206-5) [`abstract_only`] *(Missing axis: `Robust/Tolerance Optimization`)*
  - *What this paper did:* This study presents an integrated SCAPS-1D simulation and explainable machine learning framework for the performance optimization of lead-free \(\hbox {Cs}_{2}\hbox {AgInBr}_{6}\) double perovskite solar cells (PSCs).
- **A comprehensive analysis on novel lead-free vacancy ordered K2NiCl6 based perovskite solar cell using DFT, SCAPS-1D simulation and machine learning** (Md. Al – Imran, Md. Minhazul Haque, Md. Tayyab Ameri Turan et al., 2026 — *Discover Electronics*) | DOI: `10.1007/s44291-026-00199-7` | [Source](https://doi.org/10.1007/s44291-026-00199-7) [`full_text`] *(Missing axis: `Robust/Tolerance Optimization`)*
  - *What this paper did:* The current research investigates a novel double perovskite halide absorber K2NiCl6 regarding its structural stability as well as electronic and optical properties using Density Functional Theory (DFT) calculations.

## `TOPIC-4` Spectrum- and illuminance-agnostic design of RoHS-compliant lead-free indoor photovoltaics using SCAPS-1D and ML

- **Research Question:** How do optimal device architectures, band alignments, and shunt-resistance thresholds for wide-gap lead-free indoor PSCs shift across diverse indoor lamp spectra (warm/cool WLED, fluorescent, halogen) and dim-to-bright illuminance (50-1000 lux)?
- **Gap Classification:** **`Partially addressed`**
- **1. Novelty (Overlap Signal):** Found 1 direct overlap paper(s) matching all required axes and 63 close partial overlap(s). Inspect those exact papers to determine what narrower sub-problem remains open.
- **2. Importance:** Unassessed automatically (requires domain researcher judgment)
- **3. Feasibility:** Unassessed automatically (requires tool, parameter, and data verification)
- **4. Evidence Confidence:** `high` — Broad multi-source pool (842 papers). 25/842 checked records include parsed full text.
- **How Proposed Work Differs:** Requires manual comparison against closest partial/direct overlaps listed below.

### Confirmed Facts (Search Scope & Counts)
- Checked 842 deduplicated records (25 full-text, 817 abstract/metadata-only).
- Direct N/N active-usage matches: 1; background-mention-only matches: 1; (N-1)/N partial overlaps: 63.
- Per-axis active-usage counts: Simulator=325, Lead-Free Indoor Absorber=252, Multi-Spectrum / Lux Indoor PV=28, ML Optimization=311.
- **Queries Executed:** `SCAPS-1D indoor photovoltaic machine learning lead-free perovskite`; `indoor perovskite solar cell LED fluorescent lux SCAPS-1D machine learning`; `Cs2AgBiBr6 Cu2AgBiI6 indoor photovoltaic SCAPS-1D optimization`; `indoor photovoltaic shunt resistance spectrum lux machine learning perovskite`; `scaps-1d lead-free indoor photovoltaic machine learning`
- **Sources Succeeded:** arxiv, crossref, openalex | **Sources Failed:** none
- **Venues of Closest Overlapping Papers:** Scientific Reports (4), Research Square (3), Solar Energy Materials and Solar Cells (2), Next Materials (2), Discover Electronics (2), Zenodo (CERN European Organization for Nuclear Research) (2)

### Interpretations, Unanswered Questions & Evidence Limitations
- Keyword/synonym matching over free academic indices cannot guarantee global novelty; relevant papers may exist behind paywalls, under different terminology, or in recent unindexed preprints.
- Most checked records (817/842) are abstract/metadata-only; methods or sub-experiments described only in main text or supplementary information may not appear.
- 1 paper(s) matched all axes only via background/introduction mentions and were separated from direct collisions; manually verify them if unsure.
- Most frequent missing element among closest neighbors is 'Multi-Spectrum / Lux Indoor PV' (62/63 partial overlaps).
- *What remains to verify:* Verify from full texts of the top 5 partial-overlap papers whether the missing component is truly absent or simply omitted from abstracts.
- *What remains to verify:* Inspect the 1 direct-overlap paper(s) to check whether your proposed scope differs substantively or duplicates existing results.

### Closest Direct Overlaps (1 paper(s) actively using all 4 concept axes)
- **Machine learning–guided SCAPS-1D design of lead-free CH₃NH₃SnI₃ perovskite solar cells with 40.17% simulated PCE** (Md Arifur Rahman, Mohammad Jahangir Alam, 2026 — *Journal of Materials Science Materials in Engineering*) | DOI: `10.1186/s40712-026-00426-9` | [Source](https://doi.org/10.1186/s40712-026-00426-9) [`full_text`]
  - *What this paper did:* We integrate large-scale SCAPS-1D simulation with machine learning (ML) to co-optimize hole-transport layers (HTLs) and absorber engineering in lead-free perovskite solar cells.

### Background-Mention-Only Hits (1 paper(s) — NOT counted as direct usage collisions)
- **Advancement of technology towards developing perovskite-based solar cells for renewable energy harvesting and energy transformation applications** (Mohammed-Ibrahim Jamesh, Haihang Tong, Minshu Du et al., 2025 — *npj Materials Sustainability*) | DOI: `10.1038/s44296-025-00073-9` | [Source](https://doi.org/10.1038/s44296-025-00073-9) [`full_text`] *(Mentioned in background only: `Simulator`, `Multi-Spectrum / Lux Indoor PV`)*
  - *What this paper did:* This review comprehensively examines the latest strategies for developing high-performance perovskite solar cells (PSCs) including lead-free PSCs, lead-based PSCs (covering power-conversion-efficiencies (PCEs)...

### Closest Partial Overlaps (63 paper(s) matching 3/4 axes)
- **SCAPS-1D and machine learning-assisted optimization of lead-free Cs3Bi2I9-based perovskite solar cells** (Md. Kamrul Hasan, Mohammad Ruhul Amin Bhuiyan, Hayati Mamur et al., 2026 — *Physica B Condensed Matter*) | DOI: `10.1016/j.physb.2026.418696` | [Source](https://doi.org/10.1016/j.physb.2026.418696) [`abstract_only`] *(Missing axis: `Multi-Spectrum / Lux Indoor PV`)*
  - *What this paper did:* Title-only metadata record (no abstract/full text retrieved from openalex).
- **Design and optimization of lead-free double perovskite solar cells using SCAPS-1D and machine learning approach** (Md Amanullah Saifee, Javid Ali, Mohd. Shahid Khan, 2026 — *MRS Communications*) | DOI: `10.1557/s43579-026-00997-w` | [Source](https://doi.org/10.1557/s43579-026-00997-w) [`abstract_only`] *(Missing axis: `Multi-Spectrum / Lux Indoor PV`)*
  - *What this paper did:* Title-only metadata record (no abstract/full text retrieved from openalex).
- **Evaluating the performances of lead-free KSn0.5Ge0.5I3 perovskite solar cell using SCAPS-1D and machine learning approaches** (Md. Al Amin, Md Farhad Hossain, Most. Marzia Khatun et al., 2026 — *Solar Energy Materials and Solar Cells*) | DOI: `10.1016/j.solmat.2026.114692` | [Source](https://doi.org/10.1016/j.solmat.2026.114692) [`abstract_only`] *(Missing axis: `Multi-Spectrum / Lux Indoor PV`)*
  - *What this paper did:* Title-only metadata record (no abstract/full text retrieved from openalex).
- **Efficiency enhancement of lead-free CH3NH3SnI3 perovskite solar cells using SCAPS-1D simulation and machine learning optimization** (Md  Nurnabe Sagor, Rayhan Miah, Shahariar Emon et al., 2026 — *Next Materials*) | DOI: `10.1016/j.nxmate.2026.103267` | [Source](https://doi.org/10.1016/j.nxmate.2026.103267) [`abstract_only`] *(Missing axis: `Multi-Spectrum / Lux Indoor PV`)*
  - *What this paper did:* Developing efficient, non-toxic perovskite solar cells (PSCs) is vital for sustainable photovoltaics (PVs), yet most lead (Pb)-free materials still fall short of Pb-based performance.
- **SCAPS-1D simulation and machine learning prediction of photovoltaic performance in K2AgSbCl6 lead-free double perovskite solar cells** (Rupashree Dutta, Anwita Rudravaram, Arvini Sanjana et al., 2026 — *Next Materials*) | DOI: `10.1016/j.nxmate.2026.103797` | [Source](https://doi.org/10.1016/j.nxmate.2026.103797) [`abstract_only`] *(Missing axis: `Multi-Spectrum / Lux Indoor PV`)*
  - *What this paper did:* In this study, the non-toxic, lead-free double perovskite K 2 AgSbCl 6 is investigated as an efficient photovoltaic absorber through an integrated framework combining SCAPS-1D device simulations and machine learning...
- **SCAPS-1D and explainable machine learning framework for performance optimization of lead-free Cs2AgInBr6 double perovskite solar cells** (Rupashree Dutta, Deepika Mishra, Dayanand Ray et al., 2026 — *Discover Sustainability*) | DOI: `10.1007/s43621-026-04206-5` | [Source](https://doi.org/10.1007/s43621-026-04206-5) [`abstract_only`] *(Missing axis: `Multi-Spectrum / Lux Indoor PV`)*
  - *What this paper did:* This study presents an integrated SCAPS-1D simulation and explainable machine learning framework for the performance optimization of lead-free \(\hbox {Cs}_{2}\hbox {AgInBr}_{6}\) double perovskite solar cells (PSCs).
- **A comprehensive analysis on novel lead-free vacancy ordered K2NiCl6 based perovskite solar cell using DFT, SCAPS-1D simulation and machine learning** (Md. Al – Imran, Md. Minhazul Haque, Md. Tayyab Ameri Turan et al., 2026 — *Discover Electronics*) | DOI: `10.1007/s44291-026-00199-7` | [Source](https://doi.org/10.1007/s44291-026-00199-7) [`full_text`] *(Missing axis: `Multi-Spectrum / Lux Indoor PV`)*
  - *What this paper did:* The current research investigates a novel double perovskite halide absorber K2NiCl6 regarding its structural stability as well as electronic and optical properties using Density Functional Theory (DFT) calculations.
- **Design of lead-free triple-absorber perovskite/ACIGS 2T tandem solar cell: Machine learning and SCAPS-1D approach** (Kashfi Uddin, 2026 — *Zenodo (CERN European Organization for Nuclear Research)*) | DOI: `10.5281/zenodo.18760051` | [Source](https://doi.org/10.5281/zenodo.18760051) [`abstract_only`] *(Missing axis: `Multi-Spectrum / Lux Indoor PV`)*
  - *What this paper did:* It contains all the necessary and supporting data used to publish the journal paper : Journal of Physics and Chemistry of Solids (Q1, Scopus indexed, CiteScore: 9.2, Impact Factor: 4.9, Acceptance Rate: 18%...

## `TOPIC-1` Identifying tin oxidation (self-doping), bulk defects, and interface defects in lead-free tin PSCs via SCAPS-1D AC+DC spectroscopy and ML

- **Research Question:** Can machine learning trained on multi-modal SCAPS-1D electrical outputs (J-V + C-V + C-f/admittance + impedance) disentangle Sn2+->Sn4+ background self-doping from bulk traps and buried interface traps in tin perovskite solar cells?
- **Gap Classification:** **`Partially addressed`**
- **1. Novelty (Overlap Signal):** Found 2 direct overlap paper(s) matching all required axes and 33 close partial overlap(s). Inspect those exact papers to determine what narrower sub-problem remains open.
- **2. Importance:** Unassessed automatically (requires domain researcher judgment)
- **3. Feasibility:** Unassessed automatically (requires tool, parameter, and data verification)
- **4. Evidence Confidence:** `high` — Broad multi-source pool (645 papers). 25/645 checked records include parsed full text.
- **How Proposed Work Differs:** Requires manual comparison against closest partial/direct overlaps listed below.

### Confirmed Facts (Search Scope & Counts)
- Checked 645 deduplicated records (25 full-text, 620 abstract/metadata-only).
- Direct N/N active-usage matches: 2; background-mention-only matches: 1; (N-1)/N partial overlaps: 33.
- Per-axis active-usage counts: Simulator=265, Lead-Free Tin PSC=121, AC Electrical Diagnostics=71, Inverse/Diagnostic ML=237.
- **Queries Executed:** `SCAPS-1D impedance admittance machine learning defect identification perovskite`; `Mott-Schottky admittance spectroscopy machine learning defect extraction perovskite solar cell`; `impedance spectroscopy machine learning parameter extraction perovskite solar cell`; `tin perovskite self-doping defect identification machine learning SCAPS`; `scaps-1d fasni3 impedance spectroscopy inverse`
- **Sources Succeeded:** arxiv, crossref, openalex | **Sources Failed:** none
- **Venues of Closest Overlapping Papers:** Scientific Reports (4), Journal of Optics (2), Physica Scripta (2), Next Energy (2), Journal of Materials Science Materials in Engineering (1), Next Materials (1)

### Interpretations, Unanswered Questions & Evidence Limitations
- Keyword/synonym matching over free academic indices cannot guarantee global novelty; relevant papers may exist behind paywalls, under different terminology, or in recent unindexed preprints.
- Most checked records (620/645) are abstract/metadata-only; methods or sub-experiments described only in main text or supplementary information may not appear.
- 1 paper(s) matched all axes only via background/introduction mentions and were separated from direct collisions; manually verify them if unsure.
- Most frequent missing element among closest neighbors is 'AC Electrical Diagnostics' (24/33 partial overlaps).
- *What remains to verify:* Verify from full texts of the top 5 partial-overlap papers whether the missing component is truly absent or simply omitted from abstracts.
- *What remains to verify:* Inspect the 2 direct-overlap paper(s) to check whether your proposed scope differs substantively or duplicates existing results.

### Closest Direct Overlaps (2 paper(s) actively using all 4 concept axes)
- **Machine learning–guided SCAPS-1D design of lead-free CH₃NH₃SnI₃ perovskite solar cells with 40.17% simulated PCE** (Md Arifur Rahman, Mohammad Jahangir Alam, 2026 — *Journal of Materials Science Materials in Engineering*) | DOI: `10.1186/s40712-026-00426-9` | [Source](https://doi.org/10.1186/s40712-026-00426-9) [`full_text`]
  - *What this paper did:* We integrate large-scale SCAPS-1D simulation with machine learning (ML) to co-optimize hole-transport layers (HTLs) and absorber engineering in lead-free perovskite solar cells.
- **Comprehensive device optimization and thermal stability investigation of mixed-cation (FAPbI₃)₀.₉₅(MAPbBr₃)₀.₀₅ perovskite solar cells using SCAPS-1D** (Sakshi Sharma, Jai Govind Singh, Rupendra Kumar Pachauri et al., 2026 — *Scientific Reports*) | DOI: `10.1038/s41598-026-74703-0` | [Source](https://doi.org/10.1038/s41598-026-74703-0) [`full_text`]
  - *What this paper did:* Nowadays, lead halide perovskite material has gained considerable interest among researchers because of its outstanding properties like excellent absorption coefficient, abundant availability and extreme defect...

### Background-Mention-Only Hits (1 paper(s) — NOT counted as direct usage collisions)
- **Advancement of technology towards developing perovskite-based solar cells for renewable energy harvesting and energy transformation applications** (Mohammed-Ibrahim Jamesh, Haihang Tong, Minshu Du et al., 2025 — *npj Materials Sustainability*) | DOI: `10.1038/s44296-025-00073-9` | [Source](https://doi.org/10.1038/s44296-025-00073-9) [`full_text`] *(Mentioned in background only: `Simulator`)*
  - *What this paper did:* This review comprehensively examines the latest strategies for developing high-performance perovskite solar cells (PSCs) including lead-free PSCs, lead-based PSCs (covering power-conversion-efficiencies (PCEs)...

### Closest Partial Overlaps (33 paper(s) matching 3/4 axes)
- **Efficiency enhancement of lead-free CH3NH3SnI3 perovskite solar cells using SCAPS-1D simulation and machine learning optimization** (Md  Nurnabe Sagor, Rayhan Miah, Shahariar Emon et al., 2026 — *Next Materials*) | DOI: `10.1016/j.nxmate.2026.103267` | [Source](https://doi.org/10.1016/j.nxmate.2026.103267) [`abstract_only`] *(Missing axis: `AC Electrical Diagnostics`)*
  - *What this paper did:* Developing efficient, non-toxic perovskite solar cells (PSCs) is vital for sustainable photovoltaics (PVs), yet most lead (Pb)-free materials still fall short of Pb-based performance.
- **Explainable machine learning assisted SCAPS 1D optimization of lead free Cs2TiBr6/MASnI3 dual absorber perovskite solar cells** (Rabbi Al Nahiyan, Md. Najmul Mowla, Md. Adnan Sami, 2026 — *Materials Chemistry and Physics*) | DOI: `10.1016/j.matchemphys.2026.133353` | [Source](https://doi.org/10.1016/j.matchemphys.2026.133353) [`abstract_only`] *(Missing axis: `AC Electrical Diagnostics`)*
  - *What this paper did:* Title-only metadata record (no abstract/full text retrieved from openalex).
- **A comprehensive analysis on novel lead-free vacancy ordered K2NiCl6 based perovskite solar cell using DFT, SCAPS-1D simulation and machine learning** (Md. Al – Imran, Md. Minhazul Haque, Md. Tayyab Ameri Turan et al., 2026 — *Discover Electronics*) | DOI: `10.1007/s44291-026-00199-7` | [Source](https://doi.org/10.1007/s44291-026-00199-7) [`full_text`] *(Missing axis: `AC Electrical Diagnostics`)*
  - *What this paper did:* The current research investigates a novel double perovskite halide absorber K2NiCl6 regarding its structural stability as well as electronic and optical properties using Density Functional Theory (DFT) calculations.
- **SCAPS-1D Simulation Dataset and Explainable Machine Learning Code for Bio-C-Interlayered Lead-Free Perovskite Solar Cells** (Roby Mohajon, 2026 — *Zenodo (CERN European Organization for Nuclear Research)*) | DOI: `10.5281/zenodo.23341121` | [Source](https://doi.org/10.5281/zenodo.23341121) [`abstract_only`] *(Missing axis: `AC Electrical Diagnostics`)*
  - *What this paper did:* Title-only metadata record (no abstract/full text retrieved from openalex).
- **Machine-learning-accelerated SCAPS-1D design and global sensitivity analysis of a lead-free all-inorganic CsSnI3/WS2/CuI perovskite solar cell** (Mohamed Nour, Abdelkrim Benali, Salima Khaoula Reguieg et al., 2026 — *Journal of Optics*) | DOI: `10.1007/s12596-026-03346-1` | [Source](https://doi.org/10.1007/s12596-026-03346-1) [`abstract_only`] *(Missing axis: `AC Electrical Diagnostics`)*
  - *What this paper did:* Title-only metadata record (no abstract/full text retrieved from openalex).
- **Numerical modeling and machine learning insight into potassium-based lead-free $$\text {K}_{2}\text {AgSbBr}_{6}$$ perovskite solar cells using SCAPS-1D** (Rupashree Dutta, C. Vrishab, Cherukupally Vivekananda et al., 2026 — *Scientific Reports*) | DOI: `10.1038/s41598-026-71023-1` | [Source](https://doi.org/10.1038/s41598-026-71023-1) [`full_text`] *(Missing axis: `AC Electrical Diagnostics`)*
  - *What this paper did:* This study investigates the lead-free, potassium-based double perovskite K𝟐𝟐 AgSbBr𝟔𝟔 as an absorber for thin-film solar cells using SCAPS-1D simulations integrated with a machine-learning-assisted optimization...
- **PerovskiteOpt-AI: A Machine Learning-Driven Multi-Parameter Optimization Framework for Lead-Free Perovskite Solar Cell Device Architecture Using SCAPS-1D Simulation and Gaussian Process Surrogate Modeling** (Mohammed Saleh Alshaikh, 2026 — *Crystals*) | DOI: `10.3390/cryst16050310` | [Source](https://doi.org/10.3390/cryst16050310) [`abstract_only`] *(Missing axis: `AC Electrical Diagnostics`)*
  - *What this paper did:* This paper introduces PerovskiteOpt-AI, a machine learning (ML)-driven multi-parameter optimization framework that integrates SCAPS-1D device simulation with Gaussian process (GP) surrogate modeling and Bayesian...
- **Performance Optimization of Lead-Free KGeCl3 Solar Cells Using SCAPS-1D and Stacked Machine Learning Models** (Md  Amanullah Saifee, M.  Shahid Khan, Javid Ali et al., 2026) | DOI: `10.2139/ssrn.6228659` | [Source](https://doi.org/10.2139/ssrn.6228659) [`abstract_only`] *(Missing axis: `AC Electrical Diagnostics`)*
  - *What this paper did:* The development of high-efficiency and environmentally benign photovoltaic devices has stimulated growing interest in lead-free perovskite and halide-based absorber materials.

## `CONTROL-SATURATED` [CONTROL] Standard SCAPS-1D forward parameter sweep + XGBoost/RF + SHAP on single-junction lead-free PSC

- **Research Question:** Control check: Is standard forward SCAPS-1D + XGBoost/RF + SHAP optimization on a single lead-free perovskite already heavily saturated?
- **Gap Classification:** **`Already addressed`**
- **1. Novelty (Overlap Signal):** Direct overlap found in 37 paper(s) matching all required concept axes (plus 189 partial overlap(s)). Core combination appears well-established.
- **2. Importance:** Unassessed automatically (requires domain researcher judgment)
- **3. Feasibility:** Unassessed automatically (requires tool, parameter, and data verification)
- **4. Evidence Confidence:** `high` — 37 direct multi-axis overlap paper(s) retrieved.
- **How Proposed Work Differs:** Requires manual comparison against closest partial/direct overlaps listed below.

### Confirmed Facts (Search Scope & Counts)
- Checked 931 deduplicated records (25 full-text, 906 abstract/metadata-only).
- Direct N/N active-usage matches: 37; background-mention-only matches: 0; (N-1)/N partial overlaps: 189.
- Per-axis active-usage counts: Simulator=325, Lead-Free PSC=291, TreeML+SHAP=97.
- **Queries Executed:** `SCAPS-1D lead-free perovskite XGBoost SHAP`; `SCAPS-1D MASnI3 random forest machine learning`; `scaps-1d lead-free xgboost`; `scaps 1d lead-free xgboost`
- **Sources Succeeded:** arxiv, crossref, openalex | **Sources Failed:** none
- **Venues of Closest Overlapping Papers:** Scientific Reports (13), Physica Scripta (10), arXiv (7), RSC Advances (7), Next Materials (5), Advanced Theory and Simulations (5)

### Interpretations, Unanswered Questions & Evidence Limitations
- Keyword/synonym matching over free academic indices cannot guarantee global novelty; relevant papers may exist behind paywalls, under different terminology, or in recent unindexed preprints.
- Most checked records (906/931) are abstract/metadata-only; methods or sub-experiments described only in main text or supplementary information may not appear.
- Most frequent missing element among closest neighbors is 'TreeML+SHAP' (173/189 partial overlaps).
- *What remains to verify:* Verify from full texts of the top 5 partial-overlap papers whether the missing component is truly absent or simply omitted from abstracts.
- *What remains to verify:* Inspect the 37 direct-overlap paper(s) to check whether your proposed scope differs substantively or duplicates existing results.

### Closest Direct Overlaps (37 paper(s) actively using all 3 concept axes)
- **Machine learning–guided SCAPS-1D design of lead-free CH₃NH₃SnI₃ perovskite solar cells with 40.17% simulated PCE** (Md Arifur Rahman, Mohammad Jahangir Alam, 2026 — *Journal of Materials Science Materials in Engineering*) | DOI: `10.1186/s40712-026-00426-9` | [Source](https://doi.org/10.1186/s40712-026-00426-9) [`full_text`]
  - *What this paper did:* We integrate large-scale SCAPS-1D simulation with machine learning (ML) to co-optimize hole-transport layers (HTLs) and absorber engineering in lead-free perovskite solar cells.
- **Efficiency enhancement of lead-free CH3NH3SnI3 perovskite solar cells using SCAPS-1D simulation and machine learning optimization** (Md  Nurnabe Sagor, Rayhan Miah, Shahariar Emon et al., 2026 — *Next Materials*) | DOI: `10.1016/j.nxmate.2026.103267` | [Source](https://doi.org/10.1016/j.nxmate.2026.103267) [`abstract_only`]
  - *What this paper did:* Developing efficient, non-toxic perovskite solar cells (PSCs) is vital for sustainable photovoltaics (PVs), yet most lead (Pb)-free materials still fall short of Pb-based performance.
- **SCAPS-1D simulation and machine learning prediction of photovoltaic performance in K2AgSbCl6 lead-free double perovskite solar cells** (Rupashree Dutta, Anwita Rudravaram, Arvini Sanjana et al., 2026 — *Next Materials*) | DOI: `10.1016/j.nxmate.2026.103797` | [Source](https://doi.org/10.1016/j.nxmate.2026.103797) [`abstract_only`]
  - *What this paper did:* In this study, the non-toxic, lead-free double perovskite K 2 AgSbCl 6 is investigated as an efficient photovoltaic absorber through an integrated framework combining SCAPS-1D device simulations and machine learning...
- **SCAPS-1D and explainable machine learning framework for performance optimization of lead-free Cs2AgInBr6 double perovskite solar cells** (Rupashree Dutta, Deepika Mishra, Dayanand Ray et al., 2026 — *Discover Sustainability*) | DOI: `10.1007/s43621-026-04206-5` | [Source](https://doi.org/10.1007/s43621-026-04206-5) [`abstract_only`]
  - *What this paper did:* This study presents an integrated SCAPS-1D simulation and explainable machine learning framework for the performance optimization of lead-free \(\hbox {Cs}_{2}\hbox {AgInBr}_{6}\) double perovskite solar cells (PSCs).
- **A comprehensive analysis on novel lead-free vacancy ordered K2NiCl6 based perovskite solar cell using DFT, SCAPS-1D simulation and machine learning** (Md. Al – Imran, Md. Minhazul Haque, Md. Tayyab Ameri Turan et al., 2026 — *Discover Electronics*) | DOI: `10.1007/s44291-026-00199-7` | [Source](https://doi.org/10.1007/s44291-026-00199-7) [`full_text`]
  - *What this paper did:* The current research investigates a novel double perovskite halide absorber K2NiCl6 regarding its structural stability as well as electronic and optical properties using Density Functional Theory (DFT) calculations.
- **Machine learning and SHAP approach for optimization of lead-free Cs2PdBr6/Rb2AgBiI6 double perovskite dual absorber solar cell using SCAPS-1D** (C. V. M. Chaturvedi, G. Venkateswarlu, Sagar Bhattarai et al., 2026 — *Optics & Laser Technology*) | DOI: `10.1016/j.optlastec.2026.116980` | [Source](https://doi.org/10.1016/j.optlastec.2026.116980) [`abstract_only`]
  - *What this paper did:* Title-only metadata record (no abstract/full text retrieved from openalex).
- **Computational Investigation and Defect-Related Optimization of Lead-Free Cs₂AgBiBr₆ Double-Perovskite Solar Cells Using DFT, SCAPS-1D, and Machine Learning** (Sameer Pandey, 2026 — *Research Square*) | DOI: `10.21203/rs.3.rs-10810357/v1` | [Source](https://doi.org/10.21203/rs.3.rs-10810357/v1) [`full_text`]
  - *What this paper did:* The electronic complexities and simulated PV performances of the lead-free double perovskite Cs₂AgBiBr₆ were investigated using complementary computational tools such as Density Functional Theory (DFT) calculations...
- **Machine Learning Assisted Optimization of Lead-Free Dual Perovskite (Cs2SnBr6 and RbGeBr3) / ACIGS Tandem Solar Cells Using SCAPS-1D Simulation** (Kashfi Uddin, Khondaker Nizam, Rakib Sourav, 2026) | DOI: `10.1364/opticaopen.34729989.v1` | [Source](https://doi.org/10.1364/opticaopen.34729989.v1) [`abstract_only`]
  - *What this paper did:* This Study focuses on the design, simulation, and performance prediction of a novel photovoltaic device using SCAPS-1D combined with machine learning techniques.

### Closest Partial Overlaps (189 paper(s) matching 2/3 axes)
- **SCAPS-1D and machine learning-assisted optimization of lead-free Cs3Bi2I9-based perovskite solar cells** (Md. Kamrul Hasan, Mohammad Ruhul Amin Bhuiyan, Hayati Mamur et al., 2026 — *Physica B Condensed Matter*) | DOI: `10.1016/j.physb.2026.418696` | [Source](https://doi.org/10.1016/j.physb.2026.418696) [`abstract_only`] *(Missing axis: `TreeML+SHAP`)*
  - *What this paper did:* Title-only metadata record (no abstract/full text retrieved from openalex).
- **Design and optimization of lead-free double perovskite solar cells using SCAPS-1D and machine learning approach** (Md Amanullah Saifee, Javid Ali, Mohd. Shahid Khan, 2026 — *MRS Communications*) | DOI: `10.1557/s43579-026-00997-w` | [Source](https://doi.org/10.1557/s43579-026-00997-w) [`abstract_only`] *(Missing axis: `TreeML+SHAP`)*
  - *What this paper did:* Title-only metadata record (no abstract/full text retrieved from openalex).
- **Evaluating the performances of lead-free KSn0.5Ge0.5I3 perovskite solar cell using SCAPS-1D and machine learning approaches** (Md. Al Amin, Md Farhad Hossain, Most. Marzia Khatun et al., 2026 — *Solar Energy Materials and Solar Cells*) | DOI: `10.1016/j.solmat.2026.114692` | [Source](https://doi.org/10.1016/j.solmat.2026.114692) [`abstract_only`] *(Missing axis: `TreeML+SHAP`)*
  - *What this paper did:* Title-only metadata record (no abstract/full text retrieved from openalex).
- **Explainable machine learning assisted SCAPS 1D optimization of lead free Cs2TiBr6/MASnI3 dual absorber perovskite solar cells** (Rabbi Al Nahiyan, Md. Najmul Mowla, Md. Adnan Sami, 2026 — *Materials Chemistry and Physics*) | DOI: `10.1016/j.matchemphys.2026.133353` | [Source](https://doi.org/10.1016/j.matchemphys.2026.133353) [`abstract_only`] *(Missing axis: `TreeML+SHAP`)*
  - *What this paper did:* Title-only metadata record (no abstract/full text retrieved from openalex).
- **Design of lead-free triple-absorber perovskite/ACIGS 2T tandem solar cell: Machine learning and SCAPS-1D approach** (Kashfi Uddin, 2026 — *Zenodo (CERN European Organization for Nuclear Research)*) | DOI: `10.5281/zenodo.18760051` | [Source](https://doi.org/10.5281/zenodo.18760051) [`abstract_only`] *(Missing axis: `TreeML+SHAP`)*
  - *What this paper did:* It contains all the necessary and supporting data used to publish the journal paper : Journal of Physics and Chemistry of Solids (Q1, Scopus indexed, CiteScore: 9.2, Impact Factor: 4.9, Acceptance Rate: 18%...
- **Machine Learning-Guided SCAPS-1D Optimization of Lead-Free Cs2TiI4Br2 Perovskite Solar Cells for High-Efficiency and Sustainability** (Md. Shamim Reza, Hmoud Al-Dmour, B. V. Kheswa et al., 2026 — *Journal of Inorganic and Organometallic Polymers and Materials*) | DOI: `10.1007/s10904-026-04224-w` | [Source](https://doi.org/10.1007/s10904-026-04224-w) [`abstract_only`] *(Missing axis: `TreeML+SHAP`)*
  - *What this paper did:* Title-only metadata record (no abstract/full text retrieved from openalex).
- **SCAPS-1D Simulation Dataset and Explainable Machine Learning Code for Bio-C-Interlayered Lead-Free Perovskite Solar Cells** (Roby Mohajon, 2026 — *Zenodo (CERN European Organization for Nuclear Research)*) | DOI: `10.5281/zenodo.23341121` | [Source](https://doi.org/10.5281/zenodo.23341121) [`abstract_only`] *(Missing axis: `TreeML+SHAP`)*
  - *What this paper did:* Title-only metadata record (no abstract/full text retrieved from openalex).
- **Machine-learning-accelerated SCAPS-1D design and global sensitivity analysis of a lead-free all-inorganic CsSnI3/WS2/CuI perovskite solar cell** (Mohamed Nour, Abdelkrim Benali, Salima Khaoula Reguieg et al., 2026 — *Journal of Optics*) | DOI: `10.1007/s12596-026-03346-1` | [Source](https://doi.org/10.1007/s12596-026-03346-1) [`abstract_only`] *(Missing axis: `TreeML+SHAP`)*
  - *What this paper did:* Title-only metadata record (no abstract/full text retrieved from openalex).
