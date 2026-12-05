# Stage 7 design: a control-aware forecaster (EXPLORATORY; author-led)

> **Status:** design template. Every item marked **[YOU]** is written by the author in their own
> words before any code is run. The assistant implements the design the author approves.
> This stage is **exploratory**. Every sealed year of every site has already been opened, so no
> result from Stage 7 is confirmatory, and the thesis must say so.

## 1. Motivation (from Stage 6)

At Hill of Towie the upstream forecaster improved forecast skill only slightly (0.180 → 0.184) but
let the graded controller remove 26% more ramp exceedance. A forecast's error score is therefore a
poor guide to its value for control. Every forecaster so far is trained to minimise squared error
over **all** decisions, but the battery only acts around ramps.

**Question:** does training the forecaster for the decisions that matter to the controller give a
larger closed-loop gain than training it to minimise error?

**[YOU]: one paragraph in your own words explaining why you expect this to work, or not.**

## 2. Hypothesis

**[YOU]: write one primary hypothesis.** Template:

> H7: For the graded controller G at Hill of Towie (T10), the control-aware forecaster C reduces
> mean ramp exceedance compared with the upstream forecaster U, without increasing mean battery
> throughput by more than ___ kWh per episode.

Write down in advance what result you would treat as "no improvement".

## 3. The training change (choose one primary design; the others become ablations)

All the designs keep the Stage 6 features and the LightGBM settings unchanged. Only the training
objective changes.

| Option | Idea | Implementation |
|---|---|---|
| A. Ramp-weighted | Errors during large power changes count more | `sample_weight = 1 + α·|y(t+h) − y(t)| / rated` |
| B. Exceedance-event weighted | Only the events the grid ramp limit penalises count more | `sample_weight = 1 + β·1[|y(t+h) − y(t)| > ramp limit]` |
| C. Direction-aware loss | Predicting the wrong ramp direction is penalised more than an error in its size | custom LightGBM objective |
| (existing) Ramp targets | Predict the change, not the level | already built as `upstream_delta` (Stage 6, skill 0.179). Report it as a baseline |

**Decision (author, 2026-12-04): option B.** **[YOU]: justify it in two or three sentences, in your
own words.**

**Recorded before any Stage 7 run** (implementation choices, made by the assistant at the author's
request; the author may revise them before the check run):
- **Event definition:** for horizon h, the 10-minute step that **ends** at t + h exceeds the
  200 kW ramp reference used in every earlier stage: `|P(t+h) − P(t+h−10 min)| > 200 kW`. This is
  the step that would be scored as exceedance if the battery did nothing. Equality is not an event.
- **Grid:** β ∈ {0, 1, 3, 10}; β = 0 is exactly the Stage 6 upstream forecaster U.
- **Selection rule (2021 only):** choose the β with the lowest mean exceedance for G, provided G's
  mean throughput rises by no more than 19.6 kWh per episode over U (the Stage 6 U6 margin). If no
  β > 0 lowers G's exceedance compared with U, record a null result. The check on 2022–2023 is
  then still run with the β that came closest, and reported as a null.
- **Primary β is fixed in a commit before the 2022–2023 data is evaluated.**
- **Code:** `publication_v2/stage7/` (experiment, compare, tests).

## 4. Evaluation plan (no new sealed data exists)

| Step | Fit years | Evaluate | Role |
|---|---|---|---|
| 1. Tuning | 2016–2020 | 2021 | choose α or β by closed-loop exceedance of G |
| 2. Check | 2016–2021 | 2022–2023 | fixed α or β; the main exploratory result |
| 3. Previously-opened years | 2016–2023 | 2024, 2025 | descriptive only; label them "already seen in Stage 6" |
| 4. Transfer (optional) | Penmanshiel development years | Penmanshiel development year | same α or β, without re-tuning |

Statistics: as in Stage 6 (ISO-week Wilcoxon, week-block bootstrap CI), reported as estimates
with confidence intervals, **not** as confirmatory tests.

**Outcome measures:** ramp exceedance and throughput for G, P and the low-pass filter; forecast
skill; **[YOU]: one ramp-timing metric you define**, e.g. the fraction of exceedance events whose
direction was forecast correctly ten minutes ahead.

## 5. Ownership record

| Part | Who |
|---|---|
| Hypothesis, choice of design, grid, ramp-timing metric (§1–4) | **[YOU]** |
| Implementation and runs | assistant, under the author's direction |
| Interpretation and write-up | **[YOU]** |

## 6. Tuning result (2021; recorded before the 2022–2023 check)

Run: fit 2016–2020, evaluate 2021, 775 paired episodes, code `54f094c`. Outputs are in
`publication_v2/stage7/results/tune_2021/`.

Paired difference versus U (β = 0) for the graded controller G, with week-block 95% CIs:

| β | Forecast skill | G exceedance (kW) | G throughput (kWh/episode) | Within the 19.6 kWh margin? |
|---|---|---|---|---|
| 0 (U) | 0.166 | reference (−6.25% vs no battery; 144 kWh) | reference | — |
| 1 | 0.156 | −9.9 [−17.3, −2.8] (−7.12%) | +56.4 [+43.2, +70.7] | no |
| 3 | 0.122 | −8.6 [−19.9, +2.6] | +90.5 | no |
| 10 | 0.025 | +12.4 [−4.6, +28.4] | +103.3 | no |

**Decision under the pre-recorded rule: no β meets the throughput condition, so the tuning result
is null.** As the rule requires, the 2022–2023 check runs with the closest candidate, **β = 1**,
and is reported as a null on the primary criterion. The exceedance and throughput are reported
side by side.

Observations (descriptive, 2021 only):
- Event weighting lowers the error-based skill (0.166 → 0.156 at β = 1), yet it lowers G's and the
  low-pass filter's exceedance. This again shows that error skill does not track control value.
- The gain costs battery use: +39% throughput for G at β = 1. G with β = 1 (−7.12%, 200 kWh)
  still beats the binary switch P with U (−5.82%, 239 kWh) on both measures.
- The binary switch P is **hurt** by event weighting at every β (+15 to +66 kW). The weighted
  forecasts appear to swing more, which the all-or-nothing switch passes straight to the battery,
  whereas the graded weight damps it.
- The ramp-target baseline `upstream_delta` saves throughput (−16 kWh for G) but slightly increases
  exceedance (+4.8 kW).

## 7. Check result (2022–2023, β = 1 fixed in `032f885`)

Run: fit 2016–2021, evaluate 2022–2023 (the AeroUp retrofit years), 1,636 paired episodes.
Outputs are in `publication_v2/stage7/results/check_2022_2023/`.

| Paired vs U (β = 0) | G (graded) | P (binary) | Low-pass filter |
|---|---|---|---|
| Exceedance (kW) | **−7.0 [−11.5, −2.5]** | +8.1 [+0.6, +15.6] | +1.0 [−2.0, +4.1] |
| Throughput (kWh/episode) | +49.7 [+40.5, +59.2] | +56.3 [+45.8, +67.1] | +53.2 [+47.8, +58.8] |
| Reduction vs no battery: U → β = 1 | −4.10% → −4.72% | −3.44% → −2.73% | −5.20% → −5.11% |
| Throughput: U → β = 1 (kWh) | 169 → 219 | 271 → 327 | 166 → 220 |

Forecast skill: U 0.133, β = 1 0.115, `upstream_delta` 0.140.

**Primary criterion: null.** G's throughput rises by about 50 kWh, beyond the 19.6 kWh margin.

**What replicates across both periods (2021 and 2022–2023):**
1. For G, event weighting lowers exceedance (−9.9 kW and −7.0 kW, both CIs exclude zero) at a cost of
   about 50–56 kWh more throughput per episode (+29% to +39%). This is a consistent trade-off, not a
   free gain.
2. Error-based skill falls (0.166 → 0.156; 0.133 → 0.115) while G's control improves. Error skill
   does not track control value.
3. The binary switch P is made **worse** in both periods (+15.0 kW and +8.1 kW). The graded switch is
   the only controller that turns the event-weighted forecast into a gain in both periods.
4. In 2022–2023, the period in which the Stage 6 upstream features gave no gain over the neighbour
   forecaster, event weighting still helps G.
5. The low-pass filter benefits in 2021 (−6.3 kW) but not in 2022–2023 (+1.0 kW).

**Open question (post hoc; not part of the recorded design):** is the extra reduction cheaper or
dearer per kWh than simply running a more aggressive controller with U? Answering it needs a
reduction-versus-throughput frontier, for example G with U across a range of graded-weight
saturation values, on the same episodes. **[YOU]: decide whether to pursue this.**

**[YOU]: interpretation in your own words.**

## 8. Reduction-versus-throughput frontier (POST HOC; code `9ea4083`)

Added after the check results were seen, to answer: *could the same gain be had by simply running
G more aggressively with U?* G was run at eight saturation settings `skill_full` ∈ {0.05 … 1.00}
(smaller = more aggressive; 0.30 is the frozen default) with both U and β = 1, on the same episodes.
Sanity check: U at 0.30 reproduces §6–7 exactly (6.25% / 144 kWh; 4.10% / 169 kWh).
Outputs: `publication_v2/stage7/results/*/frontier.json`.

Reduction in ramp exceedance vs no battery (%), at the throughput (kWh/episode) shown:

| skill_full | 2021 U | 2021 β = 1 | 2022–23 U | 2022–23 β = 1 |
|---|---|---|---|---|
| 1.00 | 2.27 (26) | 3.26 (38) | 1.57 (32) | 2.24 (42) |
| 0.60 | 3.63 (51) | 5.05 (74) | 2.46 (62) | 3.40 (82) |
| 0.45 | 4.71 (78) | 6.22 (113) | 3.21 (94) | 4.20 (123) |
| **0.30** | **6.25 (144)** | **7.12 (200)** | **4.10 (169)** | **4.72 (219)** |
| 0.20 | 7.13 (214) | 7.25 (276) | 4.85 (245) | 4.57 (301) |
| 0.15 | 7.43 (243) | 7.56 (306) | 4.90 (276) | 4.64 (336) |
| 0.10 | 7.69 (267) | 7.63 (330) | 4.96 (298) | 4.50 (363) |
| 0.05 | 7.64 (280) | 7.77 (349) | 4.97 (316) | 4.16 (383) |

U frontier interpolated at β = 1's throughput (linear, no CI), gap = β = 1 minus U:

| Throughput region | 2021 gap (pp) | 2022–23 gap (pp) |
|---|---|---|
| low (~40 kWh) | +0.34 | +0.37 |
| moderate (~75–80 kWh) | +0.50 | +0.47 |
| mid (~115–125 kWh) | +0.69 | +0.65 |
| default (200–220 kWh) | +0.17 | +0.13 |
| high (>275 kWh) | ≈ 0 | negative (β = 1 declines) |

Paired, matched-throughput comparison (β = 1 at 0.30 vs U at 0.20, its nearest-throughput setting;
week-block 95% CI):
- 2021: exceedance +0.0 kW [−6.3, +6.4], throughput **−13.8 kWh [−26.3, −1.9]**
- 2022–23: exceedance +1.5 kW [−2.7, +6.0], throughput **−26.2 kWh [−34.3, −18.4]**

**Reading (descriptive, post hoc):**
1. The event-weighted forecast **shifts the frontier upward** at low-to-moderate battery use in both
   periods, by up to ~0.7 percentage points (about 15–20% more reduction at equal throughput). The gap
   is largest around 110–125 kWh per episode.
2. At the frozen default, β = 1 reaches the same exceedance as a more aggressive U controller with
   14–26 kWh less throughput (both CIs exclude zero). So the gain is not just "more battery".
3. At high aggressiveness the curves meet (2021) or β = 1 is worse (2022–23). Both forecasts hit a
   ceiling (~7.7% and ~5%), consistent with the forecast-quality bottleneck from Stage 6.
4. Example operating point (chosen post hoc, so **not** a result): β = 1 at `skill_full` = 0.45
   matches U's default reduction (6.22% vs 6.25%; 4.20% vs 4.10%) with **22–27% less throughput**
   (113 vs 144; 123 vs 169 kWh). Confirming this would need fresh data.

**[YOU]: decide how to present this; it is the most thesis-worthy part of Stage 7.**
