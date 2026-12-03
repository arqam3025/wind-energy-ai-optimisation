# Stage 6 results: sealed third-site test on Hill of Towie (2025), upstream-sensing forecaster

**Status:** confirmatory, run once under the frozen protocol `docs/STAGE6_CONFIRMATORY_PROTOCOL.md`
(SHA-256 `079185f1…580365f`, frozen commit `9f4ac5b`, tag `stage6-protocol-frozen`, pushed before
the sealed year was opened).

| Item | Value |
|---|---|
| Run | from a clean detached checkout of `9f4ac5b`; started 2026-12-03 23:03:11 UTC, completed 23:26:20 UTC |
| Deviations | **none**. The loader read the sealed 2025 file without error; no resume |
| Integrity | the SHA-256 of every output in `COMPLETED.json` was re-checked after the run, and all match |
| Data | Hill of Towie (21 × Siemens SWT-2.3-VS-82), control unit T10, the other 20 turbines used as forecast inputs; forecasters fitted on 2016–2023 (368,639 complete training rows) |
| Episodes | 822 paired 8-hour episodes in 51 ISO weeks (see the availability note in §4) |
| Run record | `publication_v2/stage6/results/hot_sealed_2025/run_record/` |

U = upstream-sensing forecaster; S = the Stage 4/5 neighbour forecaster (5 nearest turbines);
G = graded switch; P = binary switch. U (as a number) is the mean uncontrolled exceedance,
1,454 kW per episode.

## 1. Primary hypotheses (Holm across six, one-sided, α = 0.05)

| Test | Claim | Mean difference [95% CI] | p (Holm) | Result |
|---|---|---|---|---|
| U1 | The upstream forecast lowers exceedance for G | −16.1 kW [−25.2, −7.3] | 2.5e−03 | **supported** |
| U2 | The upstream forecast lowers exceedance for the low-pass filter | −16.2 kW [−23.9, −9.4] | 4.0e−04 | **supported** |
| U3 | G (U forecast) reduces exceedance versus no battery | −78.4 kW [−100.0, −58.0] | 7.2e−09 | **supported** |
| U4 | G uses less throughput than P | −114.4 kWh [−139.5, −91.0] | 1.7e−09 | **supported** |
| U5 | G's exceedance is non-inferior to P's (margin 14.5 kW) | −18.2 kW [−27.1, −9.3] | 1.1e−06 | **supported** |
| U6 | The U forecast adds no material battery use for G (margin 19.6 kWh) | +5.9 kWh [−3.9, +16.0] | 2.5e−03 | **supported** |

All six primary hypotheses are supported.

## 2. Secondary results (descriptive)

### 2.1 Change in ramp exceedance versus no battery (throughput in kWh per episode)

| Controller | S forecast | **U forecast** | Stage 2 LightGBM | Perfect (bound) |
|---|---|---|---|---|
| G (graded switch) | −4.28% (196) | **−5.39% (202)** | −0.38% (139) | −99.54% |
| P (binary switch) | −4.14% (321) | −4.14% (316) | +0.83% [−0.03, +1.74] (252) | −99.54% |
| Adaptive MPC | −7.18% (606) | −7.72% (599) | −1.16% (550) | −99.69% |
| Stochastic MPC | −6.06% (400) | −6.69% (398) | −0.77% (345) | −99.63% |
| Low-pass filter | −5.02% (176) | −6.13% (188) | −0.32% (138) | −71.78% |
| Graded low-pass | −3.35% (89) | −4.23% (97) | −0.31% (58) | −71.72% |
| Heuristic | −0.70% (8) | −1.03% (11) | −0.08% (1) | −96.14% |

With persistence, every skill-aware controller and the filters stay idle (0.00%), while unswitched
stochastic MPC increases exceedance by +0.66% [+0.32, +1.02] and adaptive MPC by +0.33%. With the
weak Stage 2 forecast, the **binary** switch P is marginally harmful (+0.83%, CI touching zero) and
G is not (−0.38%). There were no safety violations in any of the 32,880 episode runs.

### 2.2 Forecast skill (45,644 decisions with every forecast)

| Forecast | MAE 10 / 30 / 60 min (kW) | Skill vs persistence | Ramp correlation |
|---|---|---|---|
| persistence | 98 / 157 / 193 | 0.000 | 0.00 |
| Stage 2 LightGBM | 99 / 156 / 191 | 0.148 | 0.24 |
| S (5 nearest turbines) | 95 / 152 / 187 | 0.180 | 0.27 |
| **U (upstream sensing)** | **94 / 151 / 186** | **0.184** | **0.28** |

The ramp-delta forecast was computed by the shared preparation code but is not part of the
protocol. Its skill (0.179) is shown only for completeness in the run report.

### 2.3 Consistency across all four Hill of Towie periods (paired U − S for G)

| Period | Role | U − S exceedance for G | Throughput |
|---|---|---|---|
| 2021 (half the episodes) | development | −12.6 kW [−24.8, −0.6] | +6.1 kWh |
| 2022–2023 (half the episodes) | development | +1.9 kW [−4.9, +8.4] | +6.8 kWh |
| 2024 | validation | −8.5 kW [−16.7, −0.5] | +9.5 kWh |
| **2025** | **sealed test** | **−16.1 kW [−25.2, −7.3]** | **+5.9 kWh** |

The gain was absent in 2022–2023, the years of the AeroUp blade retrofit across the farm. This
was declared in the protocol before the test.

## 3. Interpretation

1. **The graded switch is confirmed at three wind farms.** At Hill of Towie, as at Penmanshiel,
   G matches or beats the binary switch with about a third less battery throughput (−36%) and is
   safe with weak forecasts. (Kelmarsh confirmed the binary switch; G was designed after it.)
2. **Farm-wide upstream sensing improves battery control.** With identical controllers and
   battery, G removes 26% more ramp exceedance (−4.28% → −5.39%) with no material extra cycling;
   the low-pass filter improves by a similar amount. The overall forecast-skill gain is small
   (0.180 → 0.184), so the benefit comes from better ramp timing rather than lower average error.
3. **The bottleneck is unchanged.** Even the best SCADA-only forecast leaves single-digit
   reductions, against more than 99% with a perfect forecast. Lead times inside a 3 km farm are
   only 1–4 minutes; sensing further upwind (lidar, NWP, neighbouring farms) is the next step.

## 4. Limitations

- **Availability:** the upstream forecaster needs most of the farm to be reporting (at least 11
  turbines for the direction; all 21 for the farm-change features). It was available for 822 of
  1,046 eligible episodes (79%), and all tests use those 822 paired episodes. A deployment needs a
  fallback forecaster (for example S) when inputs are missing. This was not tested here.
- **Inconsistency across years:** the gain was absent in 2022–2023 (development). Three of the four
  periods support it.
- Three UK sites, one control turbine each; a 10-minute dispatch layer; controller settings
  transferred, not tuned for this site.
