# Stage 6 confirmatory protocol: upstream-sensing forecaster at a third site (Hill of Towie, sealed 2025)

**Status: FROZEN on 2026-12-03, approved by the study author.** It is binding from the commit that writes its SHA-256 into
`publication_v2/stage6/confirmatory.py` (`PROTOCOL_SHA256`); that commit is the frozen commit. The
sealed year 2025 is downloaded and MD5-verified but has not been read.

## 1. Purpose

To test, at a third wind farm whose test year has never been seen:

- whether the **upstream-sensing forecaster** (Stage 6, designed on Hill of Towie development data)
  improves closed-loop ramp control compared with the Stage 4/5 neighbour-turbine forecaster, under
  unchanged controllers;
- whether the graded skill switch's "same benefit, less battery" result (Stage 5) replicates at a
  third site.

The design was informed by Kelmarsh and Penmanshiel, including their sealed results, and by Hill
of Towie development data (2016–2023; `docs/STAGE6_DEVELOPMENT_NOTES.md`) plus one validation check
on 2024. That is the purpose of a third-site confirmation, and it is stated here.

## 2. Data

| Item | Value |
|---|---|
| Source | Hill of Towie wind farm open dataset v2.0.0, Zenodo DOI 10.5281/zenodo.20204946, CC-BY-4.0 (`docs/DATA_ADMISSION_HILL_OF_TOWIE.md`) |
| Unit | Turbine T10 (Siemens SWT-2.3-VS-82, 2.3 MW); the other 20 turbines are used only as forecast inputs |
| Training | 2016–2023 |
| Test | **2025 (sealed)**, opened only by the frozen runner; 2026 excluded (Dynamic Yaw toggling) |
| Rules | UTC interval-end timestamps (no shift); an interval belongs to the year in which it starts; y = max(0, P); no imputation; duplicate rows resolved by the most-complete-version rule with refusal on conflict; timestamps parsed before de-duplication |

## 3. Pipeline (fixed)

- **Forecasters:** fitted once on 2016–2023 with the Stage 2 LightGBM defaults (seed 20261101),
  one model per horizon (10–60 min).
  - `upstream` (**U**): the Stage 2 features plus direction-aware upstream features (upwind
    weights max(0, cos(bearing − direction))^4 over the 20 other turbines: weighted power, power
    change over 10 and 30 min, wind speed and change, the upwind–target power gap, the total
    weight and the lead time) and farm-state features (farm power change over 10 and 30 min, the
    spread across turbines, the fraction of turbines ramping by more than 200 kW, direction sin and
    cos, and the 60-minute standard deviation of target power). Code:
    `publication_v2/stage6/features.py`.
  - `lightgbm_spatial` (**S**): the Stage 4/5 method; the Stage 2 features plus 5 features for each
    of the 5 nearest turbines (T08, T06, T12, T09, T04).
  - `lightgbm` (Stage 2 features only), `persistence`, and `perfect` (privileged upper bound).
  - The ramp-delta variant was dropped during development and is not part of this protocol.
- **Uncertainty and skill:** rolling split-conformal (48 released residuals per horizon,
  α = 0.1, at least 30 samples, targets strictly before the decision). The released skill score
  versus persistence uses the same pairs (unchanged from Stages 4–5).
- **Controllers** (unchanged code and configurations): uncontrolled, heuristic, adaptive MPC,
  stochastic MPC, **P** = `stochastic_skill` (binary switch at 0.10), **G** = `graded_mpc`
  (w = clip(skill / 0.30, 0, 1)), `lowpass_fast` (α = 0.5, SOC feedback 1/6, reference 65%), and
  `graded_lowpass`.
- **Battery and scoring:** 2 MWh, ±1 MW, SOC 40–90% (initial 65%), η = 0.95; ramp reference 200 kW
  per 10 minutes; the Stage 3.1 exceedance metric. These are the same as at Kelmarsh and
  Penmanshiel (the T10 rating, 2.3 MW, is close to their 2.05 MW).
- **Episodes:** every eligible 8-hour block of 2025 starting at 00:00, 08:00 or 16:00 UTC. One
  paired episode set is used for all forecasts and controllers.

## 4. Primary hypotheses (Holm across all six; one-sided; α = 0.05)

U is the mean uncontrolled exceedance per episode in the test set.

| ID | Claim | Contrast | Margin |
|---|---|---|---|
| U1 | The upstream forecast lowers ramp exceedance for G | exceedance(U, G) − exceedance(S, G) < 0 | 0 |
| U2 | The upstream forecast lowers ramp exceedance for the low-pass filter | exceedance(U, lowpass) − exceedance(S, lowpass) < 0 | 0 |
| U3 | G with the upstream forecast reduces exceedance versus no battery | exceedance(U, G) − exceedance(U, uncontrolled) < 0 | 0 |
| U4 | G uses less throughput than P | throughput(U, G) − throughput(U, P) < 0 | 0 |
| U5 | G's exceedance is non-inferior to P's | exceedance(U, G) − exceedance(U, P) < m | m = 0.01 U |
| U6 | The upstream forecast adds no material battery use for G | throughput(U, G) − throughput(S, G) < m | m = 0.10 × mean throughput(S, G) |

**Inference:** as in Stages 4–5.
- The unit is the ISO week: paired episode differences are averaged within each week.
- The test is a one-sided Wilcoxon signed-rank test on the weekly means minus the margin.
- 95% CIs come from a week-block bootstrap (4,000 resamples, seed 20261117).
- Code: `publication_v2/stage6/analysis.py`.

All results are reported, whatever the outcome.

**Development expectation, stated in advance** (`docs/STAGE6_DEVELOPMENT_NOTES.md`):
- **Forecast skill:** the upstream forecaster improved skill in both development periods
  (2021: 0.160 → 0.166; 2022–2023: 0.116 → 0.133).
- **Closed-loop benefit:** inconsistent.
  - 2021 (half the episodes): U1 effect −12.6 kW [−24.8, −0.6], but not supported after Holm
    correction (p = 0.067).
  - 2022–2023: G +1.9 kW [−4.9, +8.4]; low-pass +0.3 kW [−5.8, +6.4], so no gain.
  - 2024 validation (full year): G −8.5 kW [−16.7, −0.5]; low-pass −13.6 kW [−19.8, −7.1]; the
    U1–U6 code ran without defects, and all six would be supported on 2024.
- **Expected outcome:** the closed-loop gain for G appeared in 2 of 3 periods, so U1, U2 and U6
  are uncertain. U3–U5 replicated in every period.
- The hypotheses were kept unchanged after the 2022–2023 check. A non-significant result is
  reported as such and not re-analysed.

## 5. Secondary analyses (descriptive; no multiplicity claims)

1. All controllers × forecasts: change versus no battery (week-block CI), throughput, and the
   fraction of decisions idled by the binary switch.
2. Upstream − spatial paired contrasts for P, adaptive MPC and graded_lowpass.
3. Forecast skill: MAE per horizon, skill versus persistence, ramp correlation.
4. Perfect-forecast headroom; safety and accounting checks.
5. Comparison with Hill of Towie 2021 (development), 2022–2023 (second development check) and 2024
   (validation), and with the Kelmarsh and Penmanshiel sealed results.

## 6. Execution and integrity

1. **Freeze:** compute this file's SHA-256, set `PROTOCOL_SHA256`, and commit.
2. **Run once** from a clean checkout of the frozen commit:
   `python -B -m publication_v2.stage6.confirmatory --out publication_v2/stage6/runs/hot_sealed_v1`.
3. **Loader failures:** if the loader fails on the sealed file, the run stops before any outcome.
   - Only a structural check (row counts and comparisons, no values) is allowed for diagnosis.
   - A fix is allowed only if it reproduces 2016–2024 bit for bit.
   - Everything is logged as a deviation.
4. **No changes after the run:** no change to code, rules, models, controllers, margins or tests.
   Every output is SHA-256-recorded.

## 7. Pre-freeze validation (2024)

Run once with `experiment.py --stage validation` and analysed with the same code. It exists to find
defects, not to select designs; any change after it must be a documented defect fix. The TuneUp
trial (nine turbines, March–August 2024; not T10) falls in this year and is disclosed.

## 8. Known limitations (stated in advance)

- Three UK sites, with one turbine as the control unit at each.
- SCADA-only forecasts. Upstream lead times at this farm are short (about 1–4 minutes), so the
  gain is concentrated at the shortest horizons.
- A 10-minute dispatch layer.
- Controller settings and the graded-switch end points were not tuned for Hill of Towie.
