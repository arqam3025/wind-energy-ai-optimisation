# Stage 6 development notes: upstream-sensing forecaster at Hill of Towie (third site)

Development data only (admission record: `docs/DATA_ADMISSION_HILL_OF_TOWIE.md`). Control unit
T10; forecasters fitted on 2016–2020 and evaluated on 2021. The validation year (2024) and the
sealed year (2025) have not been opened.

## Scope (reduced plan agreed on 2026-12-03)

Because of the time left before the submission deadline, Stage 6 keeps two improvements:
- **upstream sensing:** direction-aware upwind turbines plus farm-state features;
- **ramp-targeted labels.**

Farm-level control, a ramp-specific skill switch and an economic objective are left for future
work. The controllers are unchanged from Stages 4–5.

## Loader findings (development data)

- Monthly files repeat their boundary timestamp. The year grid counts intervals by start, as in
  Stages 4–5.
- In 2017, some midnights are written as a bare date (`2017-07-01`), so the same instant appears in
  two textual forms at month boundaries. Timestamps are now parsed before duplicate resolution, and
  the conflict check still applies. No conflicting duplicates were found in 2016–2021.
- T10 missing data: 0.1–1.4% per year.

## Forecast skill, T10, evaluation 2021 (41,083 decisions with all forecasts)

| Forecast | MAE 10 / 30 / 60 min (kW) | Skill vs persistence | Ramp correlation |
|---|---|---|---|
| persistence | 84 / 133 / 163 | 0.000 | 0.00 |
| lightgbm (Stage 2) | 86 / 134 / 165 | 0.124 | 0.23 |
| lightgbm_spatial (Stage 4/5 method, 5 nearest: T08, T06, T12, T09, T04) | 83 / 131 / 162 | 0.160 | 0.26 |
| **upstream** | 82 / 131 / 162 | **0.166** | **0.28** |
| upstream_delta | **80 / 130 / 160** | 0.156 | 0.26 |

## Closed loop, 2021, every second episode (388 episodes, 45 ISO weeks)

Change in ramp exceedance versus no battery (throughput in kWh per episode):

| Controller | lightgbm_spatial | upstream | upstream_delta |
|---|---|---|---|
| G = graded_mpc | −5.36% (148) | **−6.46% (154)** | −6.01% (132) |
| P = stochastic_skill | −4.78% (241) | **−6.03% (254)** | −5.82% (226) |
| adaptive MPC | −7.56% (515) | **−9.42% (509)** | −8.73% (497) |
| lowpass_fast | −6.57% (153) | **−8.38% (165)** | −8.14% (137) |

With persistence every skill-aware controller stays idle (0.00%). With a perfect forecast the MPCs
reach −99.8% and the filters −76%.

**Paired upstream − lightgbm_spatial** (weekly means, one-sided Wilcoxon, week-block bootstrap):

| Controller | Exceedance difference [95% CI] | p | Throughput difference |
|---|---|---|---|
| G | −12.6 kW [−24.8, −0.6] | 0.047 | +6.1 kWh |
| P | −14.3 kW [−30.9, +1.6] | 0.061 | +13.4 kWh |
| adaptive | −21.3 kW [−38.8, −4.8] | 0.014 | −5.1 kWh |
| lowpass_fast | −20.7 kW [−32.4, −9.6] | 0.002 | +11.8 kWh |

upstream_delta − lightgbm_spatial: G −7.4 [−19.4, +4.8]; lowpass −18.0 [−31.1, −5.2].

## Decisions (development, before validation)

1. **Primary new forecaster: `upstream` (level targets).** It gives a consistent closed-loop gain
   for every controller. `upstream_delta` is dropped: it is weaker and less consistent for G.
2. The forecast-skill gain is small (0.160 → 0.166), but the closed-loop gain is larger. The
   upstream features improve the ramp-relevant part of the forecast (ramp correlation 0.26 → 0.28)
   more than overall error.
3. The development effect for G is modest (p ≈ 0.05 on half a year). The sealed test uses every
   episode of 2025 (about twice as many). The protocol must state the effect honestly.

Next: a second development check on 2022–2023 (the AeroUp roll-out years), the 2024 validation
check, then the protocol draft for the author's approval.

## Second development check: fit 2016–2021, evaluate 2022–2023 (AeroUp roll-out years), every second episode (818 episodes)

Forecast skill (84,817 decisions): persistence 0.000; lightgbm 0.100; lightgbm_spatial 0.116;
**upstream 0.133**; upstream_delta 0.140 (ramp correlation 0.26 / 0.26 / 0.25 for spatial / upstream / delta).

| Controller | lightgbm_spatial | upstream |
|---|---|---|
| G = graded_mpc | −3.76% (167 kWh) | −3.59% (174 kWh) |
| P = stochastic_skill | −2.39% (277) | −3.21% (274) |
| adaptive MPC | −5.41% (560) | −5.26% (561) |
| lowpass_fast | −4.82% (163) | −4.79% (168) |

**Paired upstream − lightgbm_spatial:** G +1.9 kW [−4.9, +8.4] (p = 0.59); P −9.4 kW [−21.7, +2.9]
(p = 0.072); adaptive +1.8 kW [−11.0, +14.6]; lowpass +0.3 kW [−5.8, +6.4]; graded_lowpass −0.2 kW.

**Finding.** The upstream forecaster improves forecast skill in both development periods
(2021: 0.160 → 0.166; 2022–2023: 0.116 → 0.133). However, the closed-loop gain seen in 2021 does
**not** replicate in 2022–2023: there the difference for G and the low-pass filter is
indistinguishable from zero. Across all development data the closed-loop benefit is
**inconsistent**, and the 2021 effect may partly be chance.

The graded switch's Stage 5 result replicates in both periods with either forecast: G matches or
beats P with about 40% less throughput. With persistence, the switch keeps the battery idle.
Adaptive MPC with persistence slightly increased exceedance in 2022–2023 (+0.45%), which is the
harm the switch exists to prevent.

## Validation check: fit 2016–2023, evaluate 2024 (every episode: 932 episodes, 53 weeks)

Forecast skill: spatial 0.168, **upstream 0.173** (ramp correlation 0.27 → 0.28).
Paired upstream − spatial: G −8.5 kW [−16.7, −0.5] (p = 0.016, +9.5 kWh); low-pass −13.6 kW
[−19.8, −7.1]; adaptive −15.6 kW [−28.8, −2.3]; P −2.3 kW [−14.9, +9.9].
The U1–U6 analysis code run on 2024: all six would be supported (U1 p_Holm = 0.016;
U6 +9.5 kWh against a 20.0 kWh margin).

**No defects:** no safety violations; with persistence the skill-aware controllers stay idle while
adaptive MPC adds +0.54% exceedance; the perfect forecast reaches −99.7%. No change was made after
the validation check.

**Summary across the three pre-freeze periods:** the forecast-skill gain is consistent
(+0.005 to +0.017). The closed-loop gain for G appears in 2021 and 2024 but not in 2022–2023.
