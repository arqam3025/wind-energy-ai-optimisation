# Stage 6 sealed third-site test: Hill of Towie 2025 (T10)

Episodes: 822 (paired). Inference unit: ISO week; Wilcoxon on weekly means; CIs from a week-block bootstrap; Holm across all primary tests.

## Primary tests

| Test | Claim | Left − right | Margin | Mean diff [95% CI] | weeks | p (Holm) | Supported |
|---|---|---|---|---|---|---|---|
| U1 | Upstream forecast lowers exceedance for G vs the Stage 4/5 forecast | upstream/graded_mpc − lightgbm_spatial/graded_mpc | 0.0 | -16.1 [-25.2, -7.3] | 51 | 2.46e-03 | yes |
| U2 | Upstream forecast lowers exceedance for the low-pass filter | upstream/lowpass_fast − lightgbm_spatial/lowpass_fast | 0.0 | -16.2 [-23.9, -9.4] | 51 | 3.99e-04 | yes |
| U3 | G with the upstream forecast reduces exceedance vs no battery | upstream/graded_mpc − upstream/uncontrolled | 0.0 | -78.4 [-100.0, -58.0] | 51 | 7.21e-09 | yes |
| U4 | G uses less throughput than the binary switch P (upstream forecast) | upstream/graded_mpc − upstream/stochastic_skill | 0.0 | -114.4 [-139.5, -91.0] | 51 | 1.69e-09 | yes |
| U5 | G exceedance non-inferior to P (margin 1% of U; upstream forecast) | upstream/graded_mpc − upstream/stochastic_skill | 14.5 | -18.2 [-27.1, -9.3] | 51 | 1.11e-06 | yes |
| U6 | Upstream forecast adds no material battery use for G (margin 10%) | upstream/graded_mpc − lightgbm_spatial/graded_mpc | 19.6 | +5.9 [-3.9, +16.0] | 51 | 2.46e-03 | yes |

## All controllers

| Forecast | Controller | Change vs none [95% CI] | Throughput kWh/ep | Idle (binary switch) | Safety viol. |
|---|---|---|---|---|---|
| persistence | heuristic | +0.00% [+0.00, +0.00] | 0 | 0.00 | 0 |
| persistence | adaptive | +0.33% [-0.00, +0.64] | 271 | 0.00 | 0 |
| persistence | stochastic | +0.66% [+0.32, +1.02] | 129 | 0.00 | 0 |
| persistence | stochastic_skill | +0.00% [+0.00, +0.00] | 0 | 1.00 | 0 |
| persistence | graded_mpc | +0.00% [+0.00, +0.00] | 0 | 0.00 | 0 |
| persistence | lowpass_fast | +0.00% [+0.00, +0.00] | 0 | 0.00 | 0 |
| persistence | graded_lowpass | +0.00% [+0.00, +0.00] | 0 | 0.00 | 0 |
| lightgbm | heuristic | -0.08% [-0.18, +0.03] | 1 | 0.00 | 0 |
| lightgbm | adaptive | -1.16% [-2.31, -0.05] | 550 | 0.00 | 0 |
| lightgbm | stochastic | -0.77% [-1.60, +0.06] | 345 | 0.00 | 0 |
| lightgbm | stochastic_skill | +0.83% [-0.03, +1.74] | 252 | 0.56 | 0 |
| lightgbm | graded_mpc | -0.38% [-0.96, +0.15] | 139 | 0.00 | 0 |
| lightgbm | lowpass_fast | -0.32% [-0.92, +0.27] | 138 | 0.00 | 0 |
| lightgbm | graded_lowpass | -0.31% [-0.61, -0.03] | 58 | 0.00 | 0 |
| lightgbm_spatial | heuristic | -0.70% [-0.94, -0.47] | 8 | 0.00 | 0 |
| lightgbm_spatial | adaptive | -7.18% [-8.22, -6.26] | 606 | 0.00 | 0 |
| lightgbm_spatial | stochastic | -6.06% [-7.02, -5.09] | 400 | 0.00 | 0 |
| lightgbm_spatial | stochastic_skill | -4.14% [-5.20, -2.99] | 321 | 0.44 | 0 |
| lightgbm_spatial | graded_mpc | -4.28% [-4.92, -3.64] | 196 | 0.00 | 0 |
| lightgbm_spatial | lowpass_fast | -5.02% [-5.65, -4.47] | 176 | 0.00 | 0 |
| lightgbm_spatial | graded_lowpass | -3.35% [-3.76, -3.00] | 89 | 0.00 | 0 |
| upstream | heuristic | -1.03% [-1.28, -0.75] | 11 | 0.00 | 0 |
| upstream | adaptive | -7.72% [-8.96, -6.58] | 599 | 0.00 | 0 |
| upstream | stochastic | -6.69% [-7.75, -5.64] | 398 | 0.00 | 0 |
| upstream | stochastic_skill | -4.14% [-5.31, -2.96] | 316 | 0.39 | 0 |
| upstream | graded_mpc | -5.39% [-6.23, -4.58] | 202 | 0.00 | 0 |
| upstream | lowpass_fast | -6.13% [-6.87, -5.46] | 188 | 0.00 | 0 |
| upstream | graded_lowpass | -4.23% [-4.80, -3.76] | 97 | 0.00 | 0 |
| perfect | heuristic | -96.14% [-97.32, -95.00] | 306 | 0.00 | 0 |
| perfect | adaptive | -99.69% [-99.87, -99.48] | 279 | 0.00 | 0 |
| perfect | stochastic | -99.63% [-99.79, -99.44] | 259 | 0.00 | 0 |
| perfect | stochastic_skill | -99.54% [-99.76, -99.31] | 259 | 0.03 | 0 |
| perfect | graded_mpc | -99.54% [-99.76, -99.31] | 259 | 0.00 | 0 |
| perfect | lowpass_fast | -71.78% [-74.30, -69.56] | 493 | 0.00 | 0 |
| perfect | graded_lowpass | -71.72% [-74.24, -69.49] | 492 | 0.00 | 0 |

## Forecast skill on the evaluation period (secondary)

| Forecast | Decisions | MAE 10â€¦60 min (kW) | Skill vs persistence | Ramp correlation |
|---|---|---|---|---|
| persistence | 45644 | 98 136 157 172 183 193 | +0.000 | +0.00 |
| lightgbm | 45644 | 99 136 156 170 182 191 | +0.148 | +0.24 |
| lightgbm_spatial | 45644 | 95 132 152 166 178 187 | +0.180 | +0.27 |
| upstream | 45644 | 94 131 151 166 177 186 | +0.184 | +0.28 |
| upstream_delta | 45644 | 93 130 151 165 176 186 | +0.179 | +0.28 |
| perfect | 45644 | 0 0 0 0 0 0 | +1.000 | +1.00 |
