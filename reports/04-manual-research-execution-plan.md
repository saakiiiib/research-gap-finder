# Report 4 — Manual Research Execution Plan

> **Strict Division of Responsibilities**  
> No SCAPS-1D simulations were run, no synthetic simulation datasets were created, and no ML models were trained or tested by the assistant. All SCAPS-1D modeling, parameter sweeps, dataset generation, Python ML training/testing, and result evaluation below are designed for **you to execute personally**.

This plan provides a complete, step-by-step manual roadmap for your **Primary Topic (Scoped Topic 2: Physics-Guided Simulation-to-Experiment Residual $\Delta$-Learning for Planar Lead-Free Tin Perovskite Solar Cells)**, followed by a complete quick-start execution plan in **Appendix A** for your **Backup Topic (Physically Corrected Topic 1)**.

---

# PART I: PRIMARY TOPIC — SCOPED TOPIC 2

## 1. Scientific Foundation

### 1.1 Exact Research Question
In planar lead-free tin perovskite solar cells (`p-i-n` and `n-i-p`), **does injecting canonical stack-level SCAPS-1D physics priors** (radiative-limit and nominal-defect $V_{\text{OC}}, J_{\text{SC}}, \text{FF}, \text{PCE}$, band offsets $\Delta E_C, \Delta E_V$, and built-in potential $V_{bi}$) **into a residual ($\Delta$-learning) machine learning model improve out-of-publication (`GroupKFold(DOI)`) and future-year (`2021–2026`) prediction of real experimental device performance — and quantitatively decompose which processing and interface factors drive the simulation-to-experiment gap ($\Delta V_{\text{OC}}, \Delta J_{\text{SC}}, \Delta \text{FF}$)?**

### 1.2 Falsifiable Hypotheses (Test Honestly — Do Not Force Positive Outcomes!)
- **Null Hypothesis ($H_0$):** Adding canonical SCAPS-1D stack priors does not statistically improve cross-publication (`GroupKFold(DOI)`) or temporal (`2021–2026`) MAE/RMSE over a strictly tabular ML baseline using stack identities and experimental processing descriptors alone (*Tanabe* 2026 baseline).
- **Alternative Hypothesis 1 ($H_1$ — Extrapolation & Upper-Bound Physics):** Physics-guided residual modeling ($\hat{y}_{\text{lab}} = y_{\text{sim}} - \hat{\Delta y}_{\text{ML}}$) significantly reduces prediction error under **out-of-stack (LOSO)** and/or **temporal (`2021–2026`)** shifts — especially for physics-bounded quantities ($V_{\text{OC}}$ and $J_{\text{SC}}$) — and eliminates physically impossible predictions exceeding radiative/stack limits.
- **Alternative Hypothesis 2 ($H_2$ — Mechanistic Loss Decomposition):** Residual decomposition separates **stack/band-alignment losses** (captured by SCAPS-1D) from **chemistry/processing losses** (such as $\text{SnF}_2$ / reducing additives suppressing $\text{Sn}^{4+}$ self-doping, 2D passivators like `PEAI`/`EDAI2` reducing interfacial $\Delta V_{\text{OC}}$, and antisolvent/annealing controlling film coverage and $\Delta \text{FF}$).

> **Important Scientific Principle:** Even if $H_1$ holds strongly for $V_{\text{OC}}$ and $J_{\text{SC}}$ or unseen stacks, while $H_0$ holds for `FF` (which depends heavily on unrecorded lab shunt/series resistance and pinholes), **reporting exactly where 1D physics priors succeed and where unmodeled fabrication chemistry dominates is a strong, honest Q1-worthy finding.**

### 1.3 Why This Problem Matters
- Published SCAPS-1D papers routinely report `22–30%` simulated PCE for `FASnI3` and `CsSnI3`, whereas real laboratory planar tin PSCs span `~1–16%` (`median 5.50%` in pre-2021 `FASnI3` database entries).
- Pure tabular ML on experimental databases (*Tanabe*, *ACS Appl. Energy Mater.* 2026) ignores semiconductor band offsets and optical absorption physics; pure SCAPS-1D ignores precursor additives, antisolvents, and oxidation chemistry.
- Fusing both under leakage-free publication-grouped and temporal splits directly explains **why** simulated tin solar cells outperform lab devices and **which** levers close the gap.

---

## 2. Experimental Dataset Cleaning & 2021–2026 Extension Protocol (Before ML)

### Step 2.1: Download & Clean the Pre-2021 Open Perovskite Database
1. Download the official Zenodo archive (`10.5281/zenodo.5837035`, `Perovskite_database_content_all_data.csv`, `42,443` rows, `410` columns; *Jacobsson et al.*, *Nature Energy* 2021, `10.1038/s41560-021-00941-3`).
2. Apply these **strict, reproducible cleaning rules** (record the exact row count removed at every step for a PRISMA-style data-filtering table in your paper!):
   - **Rule 1 (Lead-free & Tin filter):** Keep rows where `Perovskite_composition_leadfree == True` (`1,066` rows) AND B-site contains `Sn` (`647` rows across `133` DOIs).
   - **Rule 2 (CRITICAL — Strip mislabeled Pb–Sn contamination!):** Our audit discovered that `Perovskite_composition_leadfree == True` contains **mislabeled Pb–Sn devices** whose `Pb` coefficient was omitted during manual entry — specifically:
     - `10.1002/adma.201602696` (*"Stable Low-Bandgap **Pb–Sn** Binary Perovskites for Tandem Solar Cells"*, `14.35%`, entered as `MA0.75Sn0.25I3`), and
     - `10.1002/adfm.201804427` (`17.79%`, entered as `FA0.6MA0.4Sn0.6I3`, missing `Pb0.4`!).
     - **Action:** Automatically flag and inspect EVERY row where (a) the sum of B-site stoichiometric coefficients is `< 0.95` or `> 1.05`, OR (b) `JV_default_PCE > 11%` (pre-2021 pure Sn devices rarely exceeded ~10–11.5%), OR (c) the paper title retrieved via DOI contains `"Pb"`, `"lead-tin"`, `"Sn-Pb"`, or `"Pb-Sn"`. Remove all confirmed Pb-containing rows and document this audit finding in your paper!
   - **Rule 3 (Remove 3D mesoporous & non-planar stacks):** Exclude rows where `ETL_stack_sequence`, `HTL_stack_sequence`, or `Cell_architecture` contains `mp`, `meso`, `scaffold`, `Al2O3`, or `ZrO2`. Keep strictly planar `p-i-n` and `n-i-p` devices (raw planar Sn count before Rule 2 Pb-audit: `426` rows).
   - **Rule 4 (Valid J-V & DOI check):** Require non-empty `Ref_DOI_number` and physically valid numeric `JV_default_Voc > 0`, `JV_default_Jsc > 0`, `JV_default_FF > 0` (convert `0–1` vs. `0–100%` consistently!), and `JV_default_PCE > 0`, plus `JV_light_intensity` near 1-sun (`90–110 mW/cm²`, exclude indoor/concentrator rows).
   - **Rule 5 (Deduplication):** Remove exact/near-duplicate rows sharing identical `(Ref_DOI_number, Cell_architecture, ETL_stack_sequence, Perovskite_composition_short_form, HTL_stack_sequence, Voc, Jsc, FF, PCE)` (`18` near-duplicates exist across the raw 1,066 lead-free rows).
   - **Expected clean pre-2021 cohort:** `~385–405` clean planar Sn devices across `~80–84` unique DOIs.

### Step 2.2: Manually Curate a 2021–2026 Planar Sn Extension Set (`60–100` Devices, `~30–45` DOIs)
Because the Zenodo/NOMAD archive stopped exhaustive extraction in February 2020 (`0` lead-free rows after 2020), manually curating `60–100` planar Sn devices from **2021–2026 peer-reviewed papers** serves two critical purposes:
1. Includes modern `11%–16%` tin PSCs (e.g., `FASnI3`, `PEA/FA SnI3`, `GA/FA SnI3`, `CsSnI3` planar cells with `PEDOT:PSS`, `NiOx`, `PTAA`, `MeO-2PACz`/`SAM`, `C60`/`ICBA`/`PCBM`).
2. Creates a **strict future-year temporal holdout set (`train <= 2020`, `test 2021–2026`)** with zero overlap with the pre-2021 archive!

**Minimum Required Columns for Every Curated 2021–2026 Row (match Zenodo schema exactly):**
- `Ref_DOI_number`, `Publication_year`, `Cell_architecture` (`pin` or `nip`), `Stack_family_ID`
- `Absorber_formula` (`FASnI3`, `FAMASnI3`, `CsSnI3`, `MASnI3`, `2D/3D-FASnI3`), `Perovskite_band_gap` (eV, if reported), `Perovskite_thickness_nm` (if reported; leave `NaN` if not reported — NEVER guess!)
- `HTL_material`, `ETL_material`, `Back_contact`
- `Additives_class` (multi-hot flags: `SnF2`, `SnCl2`, `reducing_agent_hydrazine_etc`, `2D_bulky_cation_PEA_EDA_GA`, `Lewis_base_passivator`)
- `Deposition_method`, `Primary_solvent` (`DMF`, `DMSO`, `DMF:DMSO`), `Antisolvent` (`CB`, `Toluene`, `DEE`, `None`), `Annealing_T_C`, `Annealing_time_min`, `Cell_area_cm2`
- `JV_Voc_V`, `JV_Jsc_mA_cm2`, `JV_FF_pct`, `JV_PCE_pct` (record **both** control and treated devices from each paper — NOT just champion cells! Including controls prevents selection bias!).

---

## 3. SCAPS-1D Preparation (Your Personal Simulation Workflow)

### 3.1 Canonical Planar Stack Architecture Strategy
Because `59.7%` of pre-2021 planar Sn rows do not report `Perovskite_thickness` and `81.1%` do not report `HTL_thickness`, **do NOT invent row-by-row thicknesses**. Instead, map every cleaned device to one of **~15–18 canonical planar stacks** covering `>80%` of the dataset (top stacks verified directly from the audited CSV):

| Stack ID | Architecture | Illuminated Front -> Back Layer Stack | Pre-2021 CSV Count (Raw Planar Sn) | Notes |
| :--- | :--- | :--- | ---: | :--- |
| `S01` | `p-i-n` | `ITO / PEDOT:PSS / FASnI3 / C60 (/BCP) / Ag` | `74` (+ `2D/3D FASnI3` variants) | Primary flagship planar Sn stack |
| `S02` | `p-i-n` | `ITO / PEDOT:PSS / FAMASnI3 / C60 (/BCP) / Ag` | `39` | Adjust $E_g$ to `1.35 eV` (mixed FA/MA) |
| `S03` | `p-i-n` | `ITO / PEDOT:PSS / FASnI3 / PCBM / Ag` | `28` (`21` w/ BCP + `7` w/o) | Key fullerene ETL comparison vs. `C60` |
| `S04` | `p-i-n` | `ITO / NiOx / FASnI3 / PCBM (/BCP) / Ag` | `~15+` (incl. `PEA-FASnI3`) | Important inorganic HTL stack |
| `S05` | `p-i-n` | `ITO / NiOx / FASnI3 / C60 (/BCP) / Ag` | Modern 2021–2026 common | High-efficiency inorganic HTL variant |
| `S06` | `p-i-n` | `ITO / CuSCN / FASnI3 / PCBM / Ag` | `7` | Inorganic Cu-based HTL benchmark |
| `S07` | `p-i-n` | `ITO / PEDOT:PSS / MASnI3 / PCBM / Ag` | `9+` | Narrow-gap `MASnI3` ($E_g \approx 1.30\text{ eV}$) |
| `S08` | `p-i-n` | `ITO / NiOx / CsSnI3 / PCBM / Ag` | `9+` | All-inorganic `CsSnI3` ($E_g \approx 1.30\text{ eV}$) |
| `S09` | `p-i-n` | `ITO / HTL-free / CsSnI3 / PCBM / Ag` | `16` | Reference HTL-free stack in CSV |
| `S10` | `p-i-n` | `ITO / MoO3 / CsSnBr3 / C60 / Ag` | `14` | Wider-gap Br-based Sn absorber ($E_g \approx 1.75\text{ eV}$) |
| `S11–S15` | `p-i-n` & `n-i-p` | `ITO/PEDOT:PSS/FASnI3/ICBA/Ag` (2021–2026), `ITO/PTAA/FASnI3/C60/Ag`, `FTO/TiO2-c/FASnI3/Spiro/Au`, `FTO/TiO2-c/FASnI3/PTAA/Au`, `FTO/SnO2/FASnI3/Spiro/Au` | Remaining planar Sn + 2021–2026 stacks | Add only stacks with `≥5` clean devices |

> **Handling Ultrathin `BCP` (5–8 nm) in SCAPS-1D:** `BCP` is a wide-gap (`~3.5 eV`) tunneling/hole-blocking buffer layer that does not behave like a bulk drift-diffusion semiconductor in 1D. Either model `C60/BCP/Ag` via an Ohmic back contact (`flat-band` or work function matching `C60` LUMO `~4.0–4.2 eV`) OR run a dedicated sensitivity check comparing flat-band contact vs. explicit thin `BCP` layer and document your choice explicitly!

### 3.2 Verified Published Material Parameters (Primary Baseline Reference Table)

All numerical values below were **verified directly from open-access full-text SCAPS-1D papers** (`Ismail et al., R. Soc. Open Sci. 2023, 10.1098/rsos.230331`; `Khatun et al., Heliyon 2023, PMC10565699`; `PMC10203109`). **Parameters with wide literature spread or unverified assumptions are explicitly marked `[SENSITIVITY CHECK REQUIRED]`.**

| Parameter (Unit) | `FASnI3` *(Absorber)* | `C60` *(ETL)* | `PCBM` *(ETL)* | `PEDOT:PSS` *(HTL — Check Note 1!)* | `NiOx` *(HTL)* | `CuSCN` *(HTL)* |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Source Citation** | Ismail et al. 2023 (`10.1098/rsos.230331`, Table 3) `[Full-Text Verified]` | Ismail et al. 2023 (Table 3) `[Full-Text Verified]` | Ismail et al. 2023 (Table 3) `[Full-Text Verified]` | Variant A: `PMC10203109` (Table 1) / Variant B: `PMC10565699` (Table 2) `[Full-Text Verified]` | Khatun et al. 2023 (`PMC10565699`, Table 2) `[Full-Text Verified]` | Ismail et al. 2023 (Table 3) `[Full-Text Verified]` |
| **Thickness $W$ ($\mu$m)** | `0.30` *(nominal; sweep `0.25–0.60`)* | `0.03–0.05` *(real lab)* / `0.15` *(Ismail)* `[CHECK]` | `0.05` *(real lab)* / `0.15` *(Ismail)* `[CHECK]` | `0.03–0.05` *(real lab)* / `0.10` *(PMC10565699)* `[CHECK]` | `0.03–0.10` `[CHECK]` | `0.05–0.15` `[CHECK]` |
| **Bandgap $E_g$ (eV)** | `1.41` | `1.70` | `2.00` | `1.55` *(Var A)* / `2.20` *(Var B)* `[SENSITIVITY CHECK]` | `3.60` | `3.40` |
| **Electron affinity $\chi$ (eV)** | `3.90` *(note: `3.52–4.00` in lit.)* | `3.90` | `3.90` | `3.63` *(Var A; $E_V=5.18\text{ eV}$)* / `2.90` *(Var B; $E_V=5.10\text{ eV}$)* `[SENSITIVITY CHECK]` | `1.46` *($E_V = 5.06\text{ eV}$; verify $E_V$ `5.0–5.4 eV` vs. `FASnI3`!)* | `2.10` *($E_V = 5.50\text{ eV}$)* |
| **Relative permittivity $\varepsilon_r$** | `8.2` | `4.2` | `4.0` | `3.0` *(Var A)* / `12.5` *(Var B)* `[CHECK]` | `11.7` | `10.0` |
| **CB DOS $N_c$ ($\text{cm}^{-3}$)** | `1.0e18` | `8.0e19` | `1.0e21` | `1.0e19` *(Var A)* / `2.2e18` *(Var B)* | `2.2e18` | `2.5e18` |
| **VB DOS $N_v$ ($\text{cm}^{-3}$)** | `1.0e18` | `8.0e19` | `2.0e20` | `1.0e19` *(Var A)* / `1.8e19` *(Var B)* | `1.8e19` | `1.8e19` |
| **Electron mobility $\mu_n$ ($\text{cm}^2/\text{V}\cdot\text{s}$)** | `22` | `8.0e-2` | `1.0e-2` | `2.0e-2` *(Var B)* `[CHECK]` | `2.8` | `2.0e-4` |
| **Hole mobility $\mu_p$ ($\text{cm}^2/\text{V}\cdot\text{s}$)** | `22` | `3.5e-3` | `1.0e-2` | `2.0e-4` *(Var B; verify experimental $\sim 10^{-2}$–$1$)* `[CHECK]` | `2.8` | `2.0e-4` |
| **Donor density $N_D$ ($\text{cm}^{-3}$)** | `0` | `2.6e17` | `1.0e20` *(test `1e17–1e19`)* | `0` | `0` | `0` |
| **Acceptor density $N_A$ ($\text{cm}^{-3}$)** | `7.0e16` *(nominal; Tier A `1e15`, sweep `1e15–1e17`)* | `0` | `0` | `1.0e18` *(Var B)* | `1.0e18` | `1.0e17` |
| **Bulk defect $N_t$ ($\text{cm}^{-3}$)** | `2.0e15` *(nominal, $\tau \approx 2.5\text{ ns}$; Tier A `1e13`)* | `1.0e14` | `1.0e14` | `1.0e15` | `1.0e15` | `1.0e14` |
| **Trap level / capture $\sigma_{n,p}$** | Neutral, Gaussian, $E_t = 0.6\text{ eV}$ above $E_V$, $\sigma = 10^{-15}\text{ cm}^2$ | `1e-15 cm²` | `1e-15 cm²` | `1e-15 cm²` | `1e-15 cm²` | `1e-15 cm²` |
| **Thermal velocity $v_{th}$ (cm/s)** | `1.0e7` *(standard SCAPS default)* | `1.0e7` | `1.0e7` | `1.0e7` | `1.0e7` | `1.0e7` |

**Crucial Notes on Unverified / Calibration-Dependent Parameters (YOU Must Check Before Running Sweeps!):**
1. **`PEDOT:PSS` optical transmission & work function (`Note 1`):** In real inverted `p-i-n` devices, `PEDOT:PSS` is a degenerate transparent conductive polymer (~30–40 nm thick, work function `5.0–5.2 eV`). Modeling `PEDOT:PSS` with `Eg = 1.55 eV` and SCAPS's default $\sqrt{h\nu - E_g}$ absorption will cause **artificial parasitic front absorption**! Verify `PEDOT:PSS` EQE transmission: use either an experimental `.abs` file for `PEDOT:PSS` (transparent in `350–900 nm`) OR `Eg ≥ 2.2–3.0 eV` with matching valence band (`chi + Eg = 5.1–5.2 eV`) and thin `30 nm` thickness so front-side parasitic loss matches real ITO/PEDOT:PSS transmittance (`~85–90%`).
2. **Radiative & Auger Recombination (`[CALIBRATION / SENSITIVITY CHECK REQUIRED]`):** Unlike many simple SCAPS papers that leave band-to-band radiative recombination $B$ and Auger coefficients $C_n, C_p$ at `0`, **you MUST enable radiative recombination** (e.g., literature $B \approx 10^{-10}\text{ cm}^3/\text{s}$ for halide perovskites — verify exact `FASnI3` PL/TRPL literature value!) and check Auger sensitivity ($C_n, C_p \sim 10^{-29}\text{–}10^{-28}\text{ cm}^6/\text{s}$) so `Tier A (Ideal)` respects the Shockley–Queisser radiative limit!
3. **Additional stacks (`MASnI3`, `CsSnI3`, `CsSnBr3`, `TiO2`, `SnO2`, `Spiro`, `PTAA`, `ICBA`):** Collect each layer's verified parameter table from peer-reviewed SCAPS-1D / experimental UPS-IPES references before building `S02–S15`, recording every citation in a single `parameter_provenance.csv` table for your Supplementary Information.
4. **Contacts & Parasitic Resistances:** Front ITO (`~4.7–5.0 eV`, check flat-band vs. fixed work function), back Ag (`~4.2–4.3 eV` for `p-i-n`) or Au (`5.1 eV` for `n-i-p`). Keep $R_s = 0, R_{\text{sh}} = \infty$ in `Tier A (Ideal)`, and test realistic published planar Sn contact resistances ($R_s \approx 2\text{–}5\,\Omega\cdot\text{cm}^2$, $R_{\text{sh}} \approx 10^3\text{–}10^4\,\Omega\cdot\text{cm}^2$) in `Tier B (Nominal)`.

### 3.3 Three Fixed Physics Tiers Per Canonical Stack (Fixed vs. Varied Parameters)
For each of your `~15–18` canonical stacks, run **three cleanly defined SCAPS-1D evaluations** at `300 K`, `AM1.5G` (`1000 W/m²`):
1. **`Tier A — Ideal Radiative Stack Baseline` (Fixed per stack):** Low bulk defect $N_t = 10^{13}\text{ cm}^{-3}$, low doping $N_A = 10^{15}\text{ cm}^{-3}$, low interface traps $N_{it} = 10^{10}\text{ cm}^{-2}$, $R_s = 0$, $R_{\text{sh}} = \infty$, radiative recombination ON, nominal thickness $W = 400\text{ nm}$.
   - *Outputs saved:* `Voc_ideal`, `Jsc_ideal`, `FF_ideal`, `PCE_ideal`, `CBO_ETL`, `VBO_HTL`, `Vbi_sim`.
2. **`Tier B — Nominal Literature Tin Baseline` (Fixed per stack):** Published nominal `FASnI3` parameters ($N_t = 2\times 10^{15}\text{ cm}^{-3}$, $N_A = 7\times 10^{16}\text{ cm}^{-3}$, $N_{it,\text{HTL}} = N_{it,\text{ETL}} = 10^{12}\text{ cm}^{-2}$, $W = 350\text{ nm}$, realistic $R_s, R_{\text{sh}}$).
   - *Outputs saved:* `Voc_nom`, `Jsc_nom`, `FF_nom`, `PCE_nom`.
3. **`Tier C — Compact Thickness & Self-Doping Sensitivity Envelope` (3 × 3 Batch Sweep per stack = 9 runs/stack):**
   - Varied parameters: $W \in \{250, 400, 600\}\text{ nm}$ and $N_A \in \{10^{15}, 10^{16}, 10^{17}\}\text{ cm}^{-3}$.
   - *Outputs saved:* sensitivity slopes $\partial \text{PCE}/\partial W$ and $\partial V_{\text{OC}}/\partial \log_{10} N_A$, plus min/max envelope across the 9 runs. *(Total SCAPS-1D workload across 18 stacks: only `18 × 11 ≈ 198` steady-state runs — easily completed in 1–2 days!)*
   - **Subgroup exact-thickness check:** For the `n ≥ 166` pre-2021 + curated devices that DO report exact `Perovskite_thickness`, interpolate (or directly simulate) at the reported thickness to test whether exact thickness improves accuracy over stack-average thickness!

### 3.4 Exact Verified SCAPS-1D Export Steps & Commands (`scaps_manual.txt` Verified)
- **GUI Method (for initial calibration & single-stack checks):**
  1. Set `Action Panel`: `T = 300 K`, `Light = AM1.5G 1 sun`, tick **`I-V`** (e.g., `0 V` to `1.2 V`, step `0.01 V`) and **`QE`** (`300 nm` to `1000 nm`, step `5 nm`).
  2. Click **Calculate: single shot**.
  3. Open `I-V` panel -> click **Save** to export `.iv` ASCII file; open `QE` panel -> click **Save** to export `.qe` ASCII file; open `Energy Bands` panel -> inspect equilibrium band alignment (`0 V`, dark) and export band-diagram plot.
- **Batch / Script Method (verified from `scaps_manual.txt`, Chapter 10, lines 5498–5537):**
  - Use `Batch set-up` + `Recorder set-up` (recording `Voc`, `Jsc`, `FF`, `eta`) for the `3 × 3` Tier C sweep per stack, OR use SCAPS script commands:
    - `save results.iv <filename>` — exports J-V ASCII curves to `scaps\results\`
    - `save results.qe <filename>` — exports EQE ASCII curves to `scaps\results\`
    - `save results.recorder <filename>` — exports summary table (`Voc, Jsc, FF, PCE`) for all batch points

### 3.5 Mandatory Physical Sanity Checks (Before Exporting Any Physics Feature to ML!)
Every canonical stack MUST pass all five checks:
1. **Shockley–Queisser ceiling check:** Verify `Voc_ideal < Voc_SQ(Eg)` and `Jsc_ideal <= Jsc_SQ(Eg)` (for `Eg = 1.41 eV`, $J_{\text{SC,SQ}} \approx 32.5\text{ mA/cm}^2$, $V_{\text{OC,SQ}} \approx 1.13\text{ V}$, $\text{PCE}_{\text{SQ}} \approx 33\%$). Any stack exceeding SQ limits has a buggy absorption/recombination setting!
2. **EQE band-edge check:** Verify EQE drops sharply near $\lambda_g = 1240 / E_g$ (`~880 nm` for `1.41 eV`) and check that front HTL (`PEDOT:PSS` or `NiOx`) is NOT spuriously absorbing visible photons (`400–700 nm`).
3. **Band-diagram sanity check:** Inspect the `Energy Bands` panel at `0 V` and `Voc` to ensure no unintended huge spike (`> 0.5 eV`) or contact Schottky barrier (`S-kink`) caused by typo'd electron affinity $\chi$ or contact work function.
4. **Experimental anchor calibration check:** Compare your `S01` (`ITO/PEDOT:PSS/FASnI3/C60/Ag`) `Tier B` curve against 3–5 well-characterized published experimental `FASnI3` cells (confirming realistic `Voc ~ 0.55–0.85 V`, `Jsc ~ 20–24 mA/cm²`, `FF ~ 65–75%`, `PCE ~ 8–14%` under realistic defects/resistances — NOT an uncalibrated `28%` curve!).
5. **Solver convergence log:** Reject any run with SCAPS convergence warnings or non-monotonic `J-V` kinks; refine mesh/voltage step if needed.

---

## 4. Machine Learning Preparation (Personal Python Implementation)

### 4.1 Core Experimental Comparison (3-Arm Ablation Design)
To test $H_0$ vs. $H_1$ fairly, train and evaluate **three strictly matched model families** across all four experimental targets (`JV_Voc_V`, `JV_Jsc_mA_cm2`, `JV_FF_pct`, `JV_PCE_pct`):

| Arm | Input Features ($X$) | Target Formulation | Purpose |
| :--- | :--- | :--- | :--- |
| **Model A (Pure Tabular Baseline)** | Categorical stack descriptors (`arch`, `absorber`, `ETL`, `HTL`) + experimental process descriptors (`additives`, `deposition`, `solvent`, `antisolvent`, `annealing T/time`, `area`, missingness indicators) | Direct $y_{\text{lab}}$ | Strict *Tanabe* (2026)-style baseline (no SCAPS-1D physics). |
| **Model B (SCAPS Physics Only)** | Canonical SCAPS-1D stack outputs (`Tier A` + `Tier B` + `Tier C` slopes + `CBO_ETL`, `VBO_HTL`, `Vbi_sim`) | Direct $y_{\text{lab}}$ (and uncalibrated `y_sim` zero-shot baseline!) | Tests how much variance 1D stack physics alone explains. |
| **Model C1 (Physics-Guided Direct)** | `Model A` features + `Model B` SCAPS-1D physics features | Direct $y_{\text{lab}}$ | Tests additive predictive value of SCAPS-1D features. |
| **Model C2 (Physics-Guided Residual $\Delta$-Learning)** | `Model A` features + `Model B` SCAPS-1D physics features | Residual $\Delta y = y_{\text{sim,ideal}} - y_{\text{lab}}$ (reconstructed as $\hat{y}_{\text{lab}} = y_{\text{sim,ideal}} - \hat{\Delta y}$ with physical bound $\Delta y \ge 0$) | Directly models the **simulation-to-experiment loss** and enforces physical ceilings! |

> **Zero-Leakage Feature Rules:** NEVER include `Ref_ID`, `Ref_DOI_number`, `Publication_year`, author names, journal names, or any other J-V metric (e.g., do NOT use lab `Voc` as an input when predicting lab `PCE`!). Fit ALL scalers, imputers, and categorical encoders strictly inside each training fold (`sklearn.pipeline.Pipeline`).

### 4.2 Suitable Algorithms (Matched to `n ≈ 450–500` Devices / `~120–140` DOIs)
Do **NOT** use deep neural networks on ~500 noisy tabular rows — they overfit severely! Use compact, well-regularized models:
1. **Ridge / ElasticNet Regression** (interpretable regularized linear baseline — tests whether linear additive shifts already capture most of the physics prior!).
2. **Random Forest Regressor** (`max_depth` tuned in `{4, 6, 8}`, `min_samples_leaf >= 5`).
3. **LightGBM / CatBoost Regressor** (shallow trees `max_depth <= 4`, strong L2 regularization `reg_lambda`, low learning rate, early stopping strictly on an inner DOI validation fold).
4. **Gaussian Process Regressor (Matern kernel) or Split-Conformal Prediction Intervals** (for calibrated uncertainty estimates on out-of-DOI predictions).

### 4.3 Mandatory Leakage-Free Validation Strategy
Run **all five** validation tests:
1. **Primary CV — Nested 5-Fold `GroupKFold(groups=Ref_DOI_number)`:** Outer 5 folds hold out entire publications (`~20%` of DOIs never seen in training); inner 4-fold `GroupKFold(DOI)` selects hyperparameters. Repeat with 5 different DOI-stratified random seeds (`StratifiedGroupKFold` by PCE quartile if available) to report mean ± std.
2. **Temporal Forward Generalization Test:** Train strictly on cleaned pre-2021 Zenodo devices (`<= 2020`), test on your newly curated `2021–2026` planar Sn devices (mirrors real-world scientific forecasting!).
3. **Leave-One-Stack-Family-Out (LOSO) Test:** Hold out an entire stack family (e.g., all `NiOx`-HTL devices or all `PCBM`-ETL devices) and test whether `Model C2` (which knows the unseen stack's SCAPS-1D band alignment and ideal limits!) generalizes better than `Model A` (which only saw one-hot stack IDs).
4. **Thickness-Reported Subgroup Sensitivity Check:** On the subset reporting exact `Perovskite_thickness` (`n ≥ 166` + curated rows), compare canonical average thickness vs. exact reported thickness.
5. **Deliberate Random-Split Leakage Diagnostic:** Run a naive random 5-fold CV *solely as a warning benchmark* to quantify how much random splitting inflates $R^2$ on lead-free data (confirming *Tanabe* 2026's finding on the tin subset).

### 4.4 Required Metrics, Statistical Tests & Diagnostic Plots
- **Metrics (per target $V_{\text{OC}}, J_{\text{SC}}, \text{FF}, \text{PCE}$):** `MAE`, `RMSE`, `R²`, `Spearman rank ρ`, `% physically impossible predictions (> y_sim,ideal)`, and `90% prediction-interval empirical coverage`.
- **Statistical Significance Test:** Compute per-DOI aggregated MAE for `Model C2` vs. `Model A`, then run a **paired Wilcoxon signed-rank test + 10,000-resample paired bootstrap CI** over DOIs (never assume independent rows within the same paper!).
- **Required Manuscript Figures:**
  1. **Data Audit & PRISMA Filtering Flow** (including explicit box highlighting the mislabeled Pb–Sn records removed from Zenodo!).
  2. **Sim-to-Lab Loss Decomposition Plot:** Stacked / grouped comparison of $\Delta V_{\text{OC}}, \Delta J_{\text{SC}}, \Delta \text{FF}$ across major planar Sn stacks (`PEDOT:PSS/C60`, `PEDOT:PSS/PCBM`, `NiOx/C60`, `CuSCN/PCBM`, pre-2021 vs. `2021–2026`).
  3. **Leakage & Generalization Benchmark Plot:** Bar chart comparing `Random CV` vs. `GroupKFold(DOI)` vs. `Temporal (2021–2026)` vs. `LOSO` across `Model A`, `Model B`, `Model C1`, and `Model C2`.
  4. **Parity Plots + Residual Error Plots** (colored by era `<=2020` vs. `2021–2026` and stack family, with 90% uncertainty bars).
  5. **SHAP Analysis on Residual Loss ($\Delta V_{\text{OC}}, \Delta J_{\text{SC}}, \Delta \text{FF}$):** Beeswarm + dependence plots showing which chemical/processing variables (e.g., $\text{SnF}_2$, 2D passivators, antisolvent, annealing $T$) explain the largest reductions in sim-to-lab voltage and fill-factor losses!

---

## 5. Validation, Failure Modes & Realistic Timeline

### 5.1 Honest Failure Modes & Pivot Criteria
- **Failure Mode 1 — `Model C2` does NOT beat `Model A` on `GroupKFold(DOI)`:**
  - *First check:* Did `Model C2` beat `Model A` on **LOSO (unseen stack)** or **Temporal (`2021–2026`)** or on **`Voc`/`Jsc`** specifically? If YES -> **do NOT pivot!** That is a genuinely insightful Q1 paper showing *when* 1D drift-diffusion priors improve generalization (unseen stacks & voltage/current bounds) vs. *when* unmodeled film-quality variance dominates (`FF`).
  - *When to pivot to Backup Topic 1:* Only if (a) after Week 2 you find you cannot realistically curate at least `~50–60` clean 2021–2026 planar Sn devices, OR (b) `Model C1/C2` shows zero advantage across *all* four targets AND *all* three regimes (`GroupKFold`, `Temporal`, `LOSO`) AND stack-level loss decomposition yields no coherent physical signal.
- **Failure Mode 2 — Uncalibrated SCAPS-1D priors produce negative residuals ($y_{\text{lab}} > y_{\text{sim,ideal}}$):**
  - *Cause:* Wrong optical absorption edge (`Eg` mismatch in mixed FA/MA or Br alloys) or parasitic HTL absorption (`PEDOT:PSS` bug!).
  - *Fix:* Re-check absorber `Eg` matching for alloyed compositions (`FAMASnI3`, `CsSnBr3`) and verify front-layer transmittance before training any ML model.

### 5.2 Realistic 10–12 Week Execution Schedule
- **Weeks 1–2 (Feasibility Gate):** Clean Zenodo CSV (apply Rules 1–5 + Pb-audit); build first 3 canonical SCAPS-1D stacks (`S01, S03, S05`); curate first `15–20` devices from 2021–2026 papers -> **Go / Pivot decision**.
- **Weeks 3–4 (2021–2026 Literature Curation):** Finish curating `60–100` clean planar Sn devices (including control + treated pairs) with 100% double-checked DOIs and units.
- **Weeks 5–6 (SCAPS-1D Canonical Stack Library):** Build remaining canonical stacks (`S02, S04, S06–S15`), pass all 5 physical sanity checks, export `Tier A`, `Tier B`, and `Tier C` tables cleanly.
- **Weeks 7–8 (Python ML Modeling & Ablations):** Implement zero-leakage pipelines for `Models A, B, C1, C2`; run `GroupKFold(DOI)`, `Temporal`, `LOSO`, `Thickness Subgroup`, and `Random-CV` diagnostic; run paired DOI statistical tests & conformal intervals.
- **Weeks 9–10 (Physical Interpretation & SHAP Loss Analysis):** Interpret $\Delta V_{\text{OC}}, \Delta J_{\text{SC}}, \Delta \text{FF}$ drivers, verify physical consistency of SHAP trends against experimental tin PSC literature, generate publication-quality figures.
- **Weeks 11–12 (Manuscript & Open Replication Package):** Write manuscript honestly stating all database limitations and 1D SCAPS assumptions; prepare clean GitHub/Zenodo supplement containing cleaned DOI-indexed CSV, SCAPS `.def` files, and Python scripts.

---

# APPENDIX A: QUICK-START PLAN FOR BACKUP TOPIC (PHYSICALLY CORRECTED TOPIC 1)

Use this plan **only if** you choose the Backup Topic (or pivot at Week 2).

### A.1 Corrected Scope (Physically Valid in SCAPS-1D!)
- **Research Question:** Can multi-modal ML combining **electronic-regime** `J-V(T, Φ)` + **high-frequency Mott–Schottky `C-V` (`100 kHz`)** + **mid/high-frequency `C-f` admittance (`1 kHz–1 MHz`)** + **`EQE`** resolve the exact non-uniqueness and buried-HTL-interface failure modes identified in *Sarker & Imtiaz* (`arXiv:2611.16750v1`, Nov 2026) — specifically disentangling **(1) $\text{Sn}^{2+}\to\text{Sn}^{4+}$ p-type self-doping ($N_A$)**, **(2) bulk deep traps ($N_{t,\text{bulk}}, E_t$)**, **(3) buried HTL/`FASnI3` interface traps ($N_{it,\text{HTL}}$)**, and **(4) `FASnI3`/ETL interface traps ($N_{it,\text{ETL}}$)** — with calibrated uncertainty / abstention under unseen multi-defect combinations?
- **CRITICAL PHYSICS BOUNDARY:** **Explicitly EXCLUDE low-frequency EIS (`< 1 kHz`)** because SCAPS-1D lacks mobile ion migration. State clearly in Section 2 that restricting AC probing to `≥ 1 kHz` (`C-f`) and `100 kHz` (`C-V`) targets the electronic trap/depletion regime, and test robustness to simulated ionic-capacitance perturbations!

### A.2 SCAPS-1D Setup & Latin Hypercube Sampling (`LHS`)
- **Primary Reference Stack:** `ITO / PEDOT:PSS (30 nm) / FASnI3 (350 nm) / C60 (30 nm) / Ag` (parameters from Section 3.2 above).
- **Out-of-Architecture Generalization Stack:** `ITO / NiOx (30 nm) / FASnI3 (350 nm) / C60 (30 nm) / Ag` (held out to test whether diagnostic features transfer across HTLs!).
- **Sampling Design (Avoiding the Grid-Split Trap of Sarker & Imtiaz 2026!):** Do **NOT** use a uniform factorial grid! Generate **`4,000–6,000` Latin Hypercube (`LHS`) samples** (plus a separate independent `1,000`-device Sobol/random test set and an **unseen-combination holdout** where specific high-defect pairs such as high `$N_A$` + high `$N_{it,\text{HTL}}$` are excluded from training!):
  - $\log_{10} N_A \in [15, 18]\text{ cm}^{-3}$ ($\text{Sn}^{4+}$ self-doping)
  - $\log_{10} N_{t,\text{bulk}} \in [13.5, 17.5]\text{ cm}^{-3}$ and trap depth $E_t \in [0.25, 0.70]\text{ eV}$ above $E_V$
  - $\log_{10} N_{it,\text{HTL}} \in [10, 15]\text{ cm}^{-2}$ (buried HTL interface)
  - $\log_{10} N_{it,\text{ETL}} \in [10, 15]\text{ cm}^{-2}$ (ETL interface)
  - Parasitic confounders: $R_s \in [1, 15]\,\Omega\cdot\text{cm}^2$, $\log_{10} R_{\text{sh}} \in [2.5, 5]\,\Omega\cdot\text{cm}^2$
- **4 Electronic-Regime Outputs Per Sample (Verified SCAPS-1D Script Commands from `scaps_manual.txt` L5498–5529):**
  1. `J-V(T, Φ)` (`save results.iv`): `1 sun` + `0.1 sun` at `300 K`, plus `1 sun` at `280 K` & `340 K` (extract $V_{\text{OC}}, J_{\text{SC}}, \text{FF}, n_{\text{id}}, E_a$, curvature features).
  2. High-f `C-V` (`save results.cv`): Dark Mott–Schottky at `100 kHz`, `-0.2 V` to `+0.8 V` (extract slope $d(1/C^2)/dV \propto 1/N_{CV}$, intercept $V_{bi}$, apparent doping profile).
  3. Mid/high-f `C-f` (`save results.cf`): Dark `0 V`, `1 kHz` to `1 MHz` (log-spaced 30 points; extract $C(f)$, $-\omega\,dC/d\omega$ peak frequency & amplitude, conductance $G/\omega$).
  4. `EQE` (`save results.qe`): `300–950 nm` (extract short-wavelength `400–500 nm` vs. long-wavelength `700–850 nm` collection ratio — directly separates front buried-HTL vs. rear ETL recombination!).

### A.3 ML Evaluation & Real-Device Sanity Check (Backup Topic 1)
- **Modality Ablation Matrix (Core Contribution):** Train identical models (`LightGBM`, `RandomForest`, `MLP/1D-CNN` on curves, plus `Quantile/Conformal` UQ) on: (1) `1-sun J-V only`, (2) `J-V(T, Φ)` (*Sarker & Imtiaz* baseline), (3) `+ High-f C-V`, (4) `+ Mid/High-f C-f`, (5) `+ EQE` (full 4-modal).
- **Mandatory Stress Tests:** (a) Independent off-grid Sobol test set; (b) **Unseen multi-mechanism combination holdout**; (c) **Gaussian measurement noise (`1%, 3%, 5%`) + simulated `5–15%` low-frequency ionic capacitance drift**; (d) **Unseen `NiOx` HTL architecture test**; (e) **Digitized Experimental Sanity Check** (digitize dark Mott–Schottky `C-V`, `C-f`, `J-V`, and `EQE` curves from 3–5 published `FASnI3` passivation papers — e.g., control vs. passivated device pairs — and verify whether the model correctly ranks the passivated cell as having lower $N_A$/$N_t$ and higher confidence, or properly abstains via high uncertainty when out-of-distribution!).
