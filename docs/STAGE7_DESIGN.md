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
