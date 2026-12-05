# How good must a wind forecast be? Skill-gated stochastic MPC for wind–battery ramp control with conformal uncertainty

*Manuscript draft. Section 3 reports three frozen confirmatory runs: simulation
(`docs/STAGE33_CONFIRMATORY_RESULTS.md`), Kelmarsh (`docs/STAGE4_REAL_DATA_RESULTS.md`) and Penmanshiel
(`docs/STAGE5_SECOND_SITE_RESULTS.md`). Every number is traceable to checksummed result files. `[CITE: …]` marks places that need a
reference: fill these from your own literature search. No reference has been invented.*

## Abstract

Battery energy storage can smooth the short-term ramps of wind generation, but the controller acts
on forecasts that may be wrong, and unnecessary cycling costs throughput and efficiency. We study
when forecast-driven ramp control pays off. We combine (i) split-conformal prediction intervals at
six horizons (10–60 min), (ii) a scenario-based stochastic model predictive controller (MPC) that
minimises the expected ramp-threshold exceedance as a mixed-integer linear program, and (iii) a
forecast-skill safety switch that keeps the battery idle unless verified, released residuals show
skill over persistence. In a pre-registered evaluation on held-out simulator seeds
(n = 150 paired scenarios per condition, 14 controllers, 9 forecast conditions), we find
that all 13 Holm-adjusted primary hypotheses hold. With skilful forecasts, the skill-gated
controller removes 87–99% of ramp-threshold exceedance relative to no battery. It is non-inferior
to a strong adaptive-margin MPC (excess ≤ 3% of the uncontrolled level) while using 25–50% less
battery throughput. With causal forecasts that lack ramp skill, unswitched MPC increases exceedance
by up to 38%; the safety switch keeps the harm within a 5% margin in all four such conditions.
Control value depends on ramp skill rather than MAE, and below a forecast-quality threshold a
simple rule-based controller performs best. Marginal conformal coverage holds (0.90–0.91), but
joint six-horizon coverage does not (0.74–0.78). A second pre-registered test on real SCADA data
(Kelmarsh wind farm, sealed years 2023–2024, 2,048 paired episodes) confirms all four real-data
hypotheses. The controller reduces ramp exceedance by 3.2% with 73% less battery throughput than
adaptive MPC, and does no harm with weak forecasts. A perfect forecast would remove 99.8%,
identifying short-term ramp forecasting as the bottleneck. A third pre-registered test at a second
wind farm (Penmanshiel, sealed 2023–2024, 2,067 episodes, no re-tuning) confirms all six hypotheses
for a graded variant of the switch, which scales the plan by the released skill instead of switching
it on or off. It matches the binary switch's reduction (3.7% against 3.3%) with 47% less battery
throughput, and replicates all four Kelmarsh findings. Adaptive MPC and a forecast-driven low-pass
filter reduce exceedance more (7.0% and 5.5%) but at a higher cost per kW avoided; the graded weight,
not the optimiser, carries the efficiency gain. A fourth pre-registered test at a third wind farm
(Hill of Towie, sealed 2025, 822 episodes) confirms all six hypotheses. The graded switch again
matches the binary switch with 36% less throughput. A direction-aware upstream-sensing forecaster,
which uses all turbines of the farm, lets the same controller remove 26% more ramp exceedance
(4.3% → 5.4%) with no material extra battery use, even though its forecast skill improves only
slightly (0.180 → 0.184). An exploratory follow-up on development data only trains the same
forecaster with extra weight on the ramps the controller is penalised for. It lowers forecast
skill, yet it shifts the graded controller's reduction-versus-throughput frontier upward in two
separate periods. The binary switch cannot use this forecast. All code, protocols, development
history and checksummed results are released.

## 1. Introduction (outline with key claims)

1. Wind variability and grid ramp-rate requirements; storage as a smoothing resource.
   [CITE: grid-code ramp-rate limits for wind/PV plants] [CITE: battery-based ramp-rate control reviews]
2. MPC is the standard framework for forecast-based storage dispatch.
   [CITE: MPC for wind–storage smoothing] [CITE: stochastic/robust MPC for renewables]
3. Forecasts are uncertain. Conformal prediction gives distribution-free marginal coverage
   under exchangeability, with known limitations for time series and multi-step horizons.
   [CITE: split conformal prediction] [CITE: conformal prediction for time series / adaptive conformal]
   [CITE: multi-horizon or joint conformal regions]
4. **Gap:** studies typically report the benefit of a controller given a forecast. They rarely ask
   (a) how much forecast skill is needed before control helps at all, and (b) how to avoid harm when
   that skill is absent. They also rarely pre-register their evaluations.
5. **Contributions:**
   - C1: a scenario-based stochastic MPC that turns horizon-wise conformal intervals into ramp
     scenarios and minimises expected exceedance exactly as a MILP;
   - C2: a causal forecast-skill safety switch computed from the verified calibration ledger;
   - C3: a forecast-quality break-even analysis that maps forecast error to control value;
   - C4: a pre-registered, checksummed evaluation protocol with full disclosure of the development
     history, including rejected hypotheses and negative results;
   - C5: a graded skill weight that scales any controller's dispatch by the released skill, and a
     sealed two-site real-data evaluation (Kelmarsh and Penmanshiel) against an industry-style
     low-pass filter baseline;
   - C6: a direction-aware upstream-sensing forecaster built from farm-wide SCADA, and a sealed
     third-site evaluation (Hill of Towie) showing that it improves closed-loop ramp control;
   - C7 (exploratory): control-aware training, in which forecast errors on ramp-exceedance events
     receive extra weight, and evidence that it helps the graded controller even though it worsens
     error-based skill.

## 2. Methods

### 2.1 System model

Time is discretised into Δt = 10 min intervals. At interval t the wind farm produces the interval-mean
power P_w,t ≥ 0 (kW). The battery (capacity E_max = 2 MWh, power limits P̄_c = P̄_d = 1 MW, SOC window
40–90%, one-way efficiencies η_c = η_d = 0.95) evolves as

  E_{t+1} = E_t + η_c P_{c,t} Δt − P_{d,t} Δt / η_d,

with binary mode variables preventing simultaneous charging and discharging. The grid exchange is
P_g,t = P_w,t + P_{d,t} − P_{c,t}. The ramp is r_t = P_g,t − P_g,t−1, and the per-interval
exceedance is e_t = max(0, |r_t| − R), with R = 200 kW per 10 min. Battery and turbine parameters
are simulation assumptions, not those of a specific installation.

### 2.2 Synthetic wind generator

Wind speed follows a seeded AR(1) process around a regime mean, with random "fronts" that redraw the
mean uniformly from [5, 13] m/s (probability 0.04 × volatility per interval):
v_t = μ_t + 0.85 (v_{t−1} − μ_t) + 0.6 · volatility · ε_t, with ε_t ~ N(0, 1). Power follows a
generic cubic curve (cut-in 3 m/s, rated 12 m/s, rated power 2 MW). One continuous realisation spans
the calibration warm-up and the scored period, so calibration residuals and scored errors come from
the same dynamics without sharing any data point. Volatility ∈ {0.7, 1.0, 1.5}.

### 2.3 Forecasters

All forecasters issue six interval-mean predictions (10–60 min) at each decision time.
- **Causal (past data only):** persistence; damped trend (damping 0.7); online mean reversion
  (local mean and lag-1 coefficient estimated over the last 4 h of released data); and a per-horizon
  inverse-MSE combination of the three. Every value they read is checked against a declared support
  window of released data and audited by the adapter.
- **Privileged oracles (benchmarks):** the true future interval means plus a Gaussian random-walk
  error across horizons with step σ ∈ {25, 50, 100, 150, 200} kW. These benchmarks place forecast
  skill on a controlled axis; they cannot be achieved by a causal forecaster.

### 2.4 Conformal intervals

For each horizon h, a rolling split-conformal interval uses the absolute residuals of the most
recent 48 released forecasts whose targets precede the decision time. The half-width is the
⌈(n+1)(1−α)⌉-th order statistic, with α = 0.1. Coverage is marginal per horizon; no joint
coverage over the six horizons is claimed. [CITE: split conformal; finite-sample quantile]

### 2.5 Fail-closed forecast–control interface

Each forecast packet carries identities, clocks, feature support and the full calibration ledger.
An adapter accepts a packet only if: every timestamp is causally consistent; every feature was
released before the decision; the conformal result replays exactly from the supplied ledger; and the
identities match a trusted registry. Rejected or missing packets cause zero-dispatch fallback; nothing
is repaired or imputed. A counterfactual test confirms the absence of leakage: changing future
outcomes leaves every earlier decision unchanged.

### 2.6 Scenario-based stochastic MPC (proposed, C1)

At each decision the controller solves, over H = 6 steps,

  min  w_r · (1/(H R)) Σ_k p_k Σ_t s_{k,t}  +  w_q · (Δt/E_use) Σ_t (P_{c,t} + P_{d,t})
       +  w_b · (1/(H E_use)) Σ_t (ℓ_t + u_t)

  s.t. s_{k,t} ≥ ±(R̃_{k,t} + Δn_t) − R,  s_{k,t} ≥ 0,
       ℓ_t ≥ E_low − E_t,  u_t ≥ E_t − E_high,  ℓ_t, u_t ≥ 0, together with the battery dynamics,
       power limits and mode constraints,

where n_t = P_{d,t} − P_{c,t}, Δn_t = n_t − n_{t−1} (n_{−1} = 0), and R̃_{k,t} is the uncontrolled
ramp in scenario k. The scenarios use five Gaussian quantile nodes (equal weights) scaled so that the
conformal interval edge maps to the normal (1−α/2) quantile. The cross-horizon dependence is
comonotone: R̃_{k,t} = W_{k,t} − W_{k,t−1}. Because expected total exceedance is a sum of per-step
expectations, only each step's marginal ramp distribution enters the objective. The weights are
w_r = 1, w_q = 0.05 and w_b = 0.05; the SOC band is 50–80%. A do-no-harm gate applies zero dispatch
unless the optimised plan improves on the zero-dispatch plan's expected cost by at least the
equivalent of 10 kW of exceedance. The problem is solved with HiGHS [CITE: HiGHS]. Every incumbent
is checked against bounds, constraints, integrality, the MIP gap and an objective recomputed
independently from the physical quantities. Only the first move is applied (receding horizon).

### 2.7 Forecast-skill safety switch (C2)

From the verified calibration ledger, the adapter computes
SS = 1 − Σ (ŷ − y)² / Σ (y_origin − y)², pooled over horizons, where y_origin is the released value
at the forecast origin (the persistence prediction). The proposed controller dispatches only if
SS > 0.10 (fixed before evaluation); otherwise the battery stays idle. SS uses released data only.

### 2.8 Comparators and ablations

Stage 3.1 controllers: no battery; deterministic MPC (point forecast); fixed-margin MPC (±200 kW
box); adaptive MPC (conformal box, worst-case per-step penalty); and a one-step ramp-following
heuristic. Ablations: no switch; switch thresholds 0, 0.05 and 0.20; no do-no-harm gate; terminal SOC
target instead of the band; point forecast only; independent-increments dependence
(R̃ spread √(σ_t² − σ_{t−1}²)).

### 2.9 Graded skill weight and low-pass baseline (Stage 5)

**Graded switch (G).** Instead of an on/off decision at SS = 0.10, the stochastic MPC plan is scaled
by w = clip(SS / 0.30, 0, 1). All planned charge and discharge flows are multiplied by w. Because the
stored energy then follows E_0 + w (E_k − E_0), every scaled plan stays inside the SOC and power
limits of the original plan, so no re-optimisation is needed. With SS ≤ 0 the battery is idle, as with
the binary switch. The end points 0 and 0.30 were chosen on simulation and Kelmarsh development data
(`docs/STAGE5_DEVELOPMENT_NOTES.md`).

**Low-pass filter baseline.** A common industrial smoothing method [CITE: low-pass / moving-average
BESS smoothing], driven by the next-interval forecast p̂: the grid target is
g_t = g_{t−1} + α (p̂ − g_{t−1}) + k (E_t − E_ref) / Δt, with α = 0.5, SOC feedback k = 1/6 per step
and E_ref at 65% SOC; the battery covers the difference within its limits. A graded variant scales
the filter's battery flow by the same weight w. The filter was added as a baseline during Kelmarsh
development (Week 1), after the sealed Kelmarsh test.

### 2.10 Upstream-sensing forecaster (Stage 6)

At each decision the farm wind direction θ is the circular mean of the nacelle positions. Each
other turbine j receives an upwind weight u_j = max(0, cos(b_j − θ))⁴, where b_j is the bearing
from the target turbine to j; turbines beside or behind the target receive no weight. The
forecaster adds the following to the Stage 2 features:
- the u-weighted upwind power, power change (10 and 30 min), wind speed and wind-speed change;
- the gap between upwind and target power (the "incoming wave");
- the total upwind weight and the along-wind lead time;
- farm-state features: farm power change, the spread across turbines, and the fraction of turbines
  currently ramping.

One LightGBM model per horizon is fitted with the Stage 2 defaults. All features use only data
released at the decision (code: `publication_v2/stage6/features.py`). The design and its
development history, including a development period without benefit, are documented in
`docs/STAGE6_DEVELOPMENT_NOTES.md`.

### 2.11 Evaluation protocol and statistics

Design decisions were made on development seeds (1000–1005) and are documented with every round,
including rejected hypotheses (`docs/STAGE33_DEVELOPMENT_NOTES.md`). The confirmatory protocol
(`docs/STAGE33_CONFIRMATORY_PROTOCOL.md`, SHA-256 `bed65ff8…`) was frozen before any held-out seed
was run. Held-out seeds 700000–700049 × 3 volatility levels give n = 150 paired scenarios per
forecast condition. Each episode has 48 scored intervals (8 h). The primary outcome is total ramp
exceedance per episode; the key secondary outcome is battery throughput.

There are 13 primary one-sided Wilcoxon signed-rank tests, Holm-adjusted at a family-wise α = 0.05:
- H1: exceedance below no battery (skilful forecasts);
- H2a: throughput below adaptive MPC;
- H2b: exceedance non-inferior to adaptive MPC, with margin 10% of the mean no-battery exceedance;
  this margin was changed from 5% after a development-seed rehearsal and is disclosed in the
  protocol, with the 5% result reported as a secondary analysis;
- H3: no material harm against no battery (forecasts without skill; margin 5%).

Effect sizes are reported as mean paired differences with seeded percentile-bootstrap 95% CIs.
The runner refuses to start if the protocol hash differs or the tree is modified. Every result file
is checksummed.

## 3. Results

The confirmatory run used 50 held-out seeds × 3 volatility levels (n = 150 paired scenarios per
condition), 9 forecast conditions and 14 controllers: 18,900 episodes from the frozen commit. Two
operational deviations occurred, an operating-system restart followed by a resume (D1) and standby
pauses (D2). Neither affects any outcome (Section 6). U denotes the mean uncontrolled exceedance,
1,484 kW per scenario.

### 3.1 Primary hypotheses

All 13 primary tests are supported after Holm correction (Table 1).

**Table 1.** Primary tests, proposed controller P minus comparator. One-sided paired Wilcoxon,
Holm-adjusted, n = 150. 95% CIs are seeded percentile bootstraps.

| Test | Forecast | Mean difference [95% CI] | p (Holm) |
|---|---|---|---|
| H1: exceedance < no battery | oracle σ25 / σ50 / σ100 | −1470.5 [−1720.7, −1240.8] / −1450.6 [−1699.1, −1221.9] / −1286.1 [−1530.9, −1061.3] kW | ≤ 1.0e−22 |
| H2a: throughput < adaptive MPC | σ25 / σ50 / σ100 | −286.1 [−311.4, −261.3] / −561.1 [−592.2, −529.2] / −393.0 [−458.2, −329.8] kWh | ≤ 4.4e−20 |
| H2b: exceedance non-inferior to adaptive (m = 148.4 kW) | σ25 / σ50 / σ100 | +8.1 [−0.7, +14.4] / +23.0 [+15.1, +32.4] / +44.3 [+19.8, +69.6] kW | ≤ 4.1e−14 |
| H3: no material harm vs no battery (m = 74.2 kW) | persistence / mean reversion / skill combination / damped trend | +0.0 / +37.8 [+17.6, +59.5] / +4.2 [−0.2, +11.6] / +0.6 [0.0, +1.8] kW | ≤ 1.0e−10 |

H2b is also supported at the originally drafted 5% margin. This analysis is secondary and
unadjusted: p ≤ 3.5e−5, although at σ100 the upper confidence bound (+69.6 kW) approaches that
margin (74.2 kW). Non-inferiority is not equivalence. Adaptive MPC retains a small but detectable
exceedance advantage at σ50 and σ100, at most 3% of U.

### 3.2 Break-even forecast quality

Figure 1 plots the change in exceedance against forecast error.
- **MAE30 ≤ 137 kW:** the MPC controllers remove 87–99% of exceedance (deterministic MPC: 79–95%).
- **Above that:** the benefit decays quickly. P gives −53% at MAE30 = 201 kW and −25% at 263 kW.
- **Causal forecasters with comparable MAE (215–297 kW) but no ramp skill:** the unswitched MPCs
  increase exceedance (Section 3.4).

Forecast MAE alone is therefore a poor predictor of control value.

### 3.3 Efficiency

Figure 2 plots throughput against exceedance. With skilful forecasts, P matches adaptive MPC's
exceedance to within 8–44 kW while using 44%, 50% and 25% less throughput at σ25, σ50 and σ100. The
fixed-margin MPC achieves similar exceedance with 1.4–4.2 times P's throughput. Deterministic and
heuristic controllers use little throughput but leave 4–9 times more exceedance than P at σ25–σ50.

### 3.4 No harm without forecast skill

Figure 3 compares the controllers under the four unskilled forecasters.
- **Without the switch:** forecast-driven MPC is harmful. Under the damped-trend forecaster,
  stochastic MPC adds +563 kW [+460, +674] per scenario (+38% of U) and adaptive MPC adds +549 kW.
- **With the switch:** P is idle in 87–100% of decisions under these forecasts, and its harm is
  0–38 kW, inside the 5% margin.
- **Remaining harm:** the largest residual (mean reversion, +37.8 kW) arises in the 13% of decisions
  in which that forecaster's released residuals briefly indicate skill.

### 3.5 Ablations

Figure 4 shows each variant minus P, pooled over the three skilful conditions.
- **Scenarios versus point forecast:** removing the scenarios (point forecast with band and gate)
  costs +90.7 kW [+76.4, +105.4] of exceedance. This is the largest effect.
- **Cost of the switch with good forecasts:** without the switch, exceedance is lower by
  8.8 kW [2.9, 15.4] and throughput is higher by 33.9 kWh.
- **Switch threshold:** the results are insensitive to thresholds between 0 and 0.20 under skilful
  forecasts. Under unskilled forecasts the threshold matters: the fraction of decisions gated under
  the skill-combination forecaster rises from 0.56 at threshold 0 to 1.00 at 0.20.
- **Do-no-harm gate:** it costs 11.6 kW and saves 43.6 kWh.
- **SOC band versus terminal target:** a terminal SOC target gives no clear exceedance change
  [−12.0, +4.0] at +170 kWh of throughput.
- **Independent-increments scenarios:** these reduce exceedance by 25.0 kW [16.3, 33.9] at +28 kWh.
  The comonotone structure was fixed as primary on development data, so this variant is reported as
  a promising alternative, not adopted after the fact.

### 3.6 Degraded forecasts and volatility

At σ150 and σ200 the rule-based heuristic achieves the lowest exceedance of all controllers (586
and 978 kW, against 698 and 1,115 kW for P). In this regime the ranking of the MPCs depends on
volatility. P is best at σ200 with low volatility but worse than deterministic and adaptive MPC at
higher volatility. With σ ≤ 50 the ranking is consistent across volatility levels.

### 3.7 Uncertainty quantification and operational checks

**Coverage (Figure 5).** Marginal coverage of the rolling split-conformal intervals is 0.90–0.91 in
every condition (nominal 0.90). Joint coverage of all six horizons is 0.74–0.78.

**Safety and accounting.** Across all 18,900 episodes:
- no SOC, power, simultaneous charge/discharge or grid-limit violations occurred;
- the energy-accounting residual stayed below 4e−12 kWh;
- every solver failure was caught by the safe fallback (P: 26 in 64,800 decisions).

**Computation time.** The median and 95th-percentile solve times per decision are 1.0 and 32 ms for
P and 16 and 45 ms for unswitched stochastic MPC. Both are far below the 10-minute control
interval.

### 3.8 Real-data validation (Kelmarsh, sealed 2023–2024)

To test whether the findings transfer to real wind, we ran a second pre-registered study on the
public Kelmarsh SCADA dataset (6 × 2.05 MW turbines, UK; DOI 10.5281/zenodo.16807551, CC-BY-4.0)
[CITE: dataset].

- **Control unit:** turbine 1, with the battery, ramp limit and controllers unchanged from
  simulation.
- **Forecasters:** trained on 2018–2021 with fixed hyperparameters. The Stage 2 feature set
  (LightGBM) and an extension with causal neighbour-turbine features, which was selected on an
  inner development split.
- **Design choices:** made on 2018–2021 and checked once on 2022 before the protocol was frozen.
- **Test:** 2023–2024 was sealed until the frozen runner opened it. It contains 2,048 paired
  8-hour episodes over 105 weeks.
- **Inference:** weekly units, which allow for serial dependence, with week-block bootstrap CIs.

**All four primary hypotheses are supported** (Table 2).

**Table 2.** Real-data primary tests: P minus comparator, Holm-adjusted, n = 105 weeks.

| Test | Forecast | Mean difference [95% CI] | p (Holm) |
|---|---|---|---|
| R1: exceedance < no battery | neighbour LightGBM | −30.6 kW [−39.7, −21.9] (−3.2%) | 1.5e−10 |
| R2: throughput < adaptive MPC | neighbour LightGBM | −429 kWh [−458, −399] | 8.8e−19 |
| R3: no harm (m = 47.9 kW) | persistence | 0.0 kW | 2.4e−24 |
| R4: no harm (m = 47.9 kW) | Stage 2 LightGBM | −3.2 kW [−9.1, +2.7] | 1.5e−18 |

The real-data benefit is small but robust. P reduces exceedance by 3.2% [2.4, 4.0], consistent
with the development year (3.1%) and the validation year (2.6%) (Figure 6).
- **Throughput:** P uses 73% less than adaptive MPC.
- **Efficiency:** the stochastic controllers achieve the highest reduction per MWh, 194–210 kW
  against 107–121 kW for margin-based MPC.
- **Headroom:** with a perfect (privileged) forecast, the same controller and battery remove
  99.8%. The gap is therefore due to the forecast, not the controller. SCADA-only forecasts reach
  a skill of only 0.12–0.15 against persistence, with a ramp correlation of about 0.25.
- **Safety switch:** unswitched stochastic MPC slightly increases exceedance with persistence
  forecasts (+0.2% [0.1, 0.4]). P does no harm with either weak forecast.
- **Cost of the switch:** at the observed skill (≈ 0.15, near the 0.10 threshold) it idles 46%
  of decisions, so P obtains about 60% of the unswitched reduction at 68% of its throughput. This
  is the intermediate-skill trade-off already seen in simulation.

No battery safety violation occurred in any of the 57,344 real-data episodes.

**Deviation.** The 2023–2024 files turned out to be cumulative exports with partially blank
duplicate rows. Two runs from the frozen code stopped at data loading before any outcome was
computed. A structural inspection approved by the author (row counts and comparisons only)
showed that the copies differ only by values replaced with NaN. The corrected loader keeps the
most complete row version and refuses on any conflict. It reproduces the development and
validation data bit for bit. The protocol and analysis were unchanged.

### 3.9 Second site (Penmanshiel, sealed 2023–2024)

We repeated the real-data design at a second wind farm whose test years had never been opened
(Penmanshiel, Scotland; WT11 as control unit, WT12–WT15 as forecast inputs; DOI
10.5281/zenodo.16807304, CC-BY-4.0) [CITE: dataset]. The forecasters were refitted on 2018–2021 with
unchanged code and hyperparameters; no controller setting was tuned for this site. Design checks used
2021 (development) and 2022 (validation). The protocol (SHA-256 `509885b8…`) was frozen and pushed
before the frozen runner opened 2023–2024, giving 2,067 paired episodes in 106 weeks. The run had no
deviations. The six primary hypotheses concern the graded switch G; P is the binary-switch controller
of Section 3.8.

**All six primary hypotheses are supported** (Table 3).

**Table 3.** Second-site primary tests, Holm-adjusted, n = 106 weeks. U = 1,041 kW.

| Test | Forecast | Contrast | Mean difference [95% CI] | p (Holm) |
|---|---|---|---|---|
| S1: exceedance < no battery | neighbour LightGBM | G − none | −38.1 kW [−49.7, −28.5] (−3.7%) | 1.4e−17 |
| S2: throughput < P | neighbour LightGBM | G − P | −82.2 kWh [−92.1, −72.5] | 1.0e−18 |
| S3: exceedance non-inferior to P (m = 10.4 kW) | neighbour LightGBM | G − P | −4.2 kW [−9.5, +0.8] | 3.7e−07 |
| S4: throughput < adaptive MPC | neighbour LightGBM | G − adaptive | −483.9 kWh [−519.6, −446.7] | 1.0e−18 |
| S5: no harm (m = 52.1 kW) | persistence | G − none | 0.0 kW | 2.2e−24 |
| S6: no harm (m = 52.1 kW) | Stage 2 LightGBM | G − none | −13.3 kW [−23.1, −5.4] | 1.0e−18 |

S5 holds by construction (the released skill of persistence is zero, so w = 0). S2 and S3 together
support the pre-registered claim of the same benefit with less battery: G reduces exceedance by 3.66%
using 91 kWh per episode, against 3.26% and 173 kWh for P (Figure 7a). The same pattern appeared in
2021 (−3.63% at 77 kWh against −3.29% at 146 kWh) and 2022 (−3.19% at 97 kWh against −3.08% at
186 kWh) (Figure 7b), so the sealed result shows no sign of overfitting to the design years.

**Replication of Kelmarsh.** All four Kelmarsh hypotheses for P hold at Penmanshiel (secondary
analysis with the same contrasts and margins): R1 −33.9 kW [−45.4, −24.0] (−3.3%, against −3.2% at
Kelmarsh); R2 −402 kWh against adaptive MPC; R3 and R4 no harm.

**Stronger reducers exist (secondary, partly post-hoc).** Adaptive MPC reduces exceedance by 7.0%
[6.1, 7.9] at 574 kWh, and the forecast-driven low-pass filter by 5.5% [4.7, 6.2] at 151 kWh. Both
exceed G (by 34.9 and 18.9 kW per episode). Per unit of battery use, however, G (4.0% per 100 kWh) and
the graded low-pass filter (5.3%) are the most efficient controllers, against 1.2% for adaptive MPC.
Applied to the filter, the graded weight gives the same reduction as G (difference +2.4 kW
[−1.5, +6.6]) with 26 kWh less throughput. With a perfect forecast, the MPC controllers remove 99.4–99.8%
of exceedance but the filters only 78%: an optimiser is needed to exploit a good forecast.

**Economic view (post-hoc, illustrative).** Pricing throughput by battery degradation and conversion
losses [CITE: Li-ion capex and cycle life; wholesale energy price], the ramp penalty at which the
battery cost is recovered is 0.08 EUR per kW of exceedance for G under central assumptions
(0.03–0.18 across scenarios), against 0.17 for P and 0.27 for adaptive MPC.

**Forecasts and safety.** The neighbour forecast reaches a skill of 0.148 against persistence (ramp
correlation 0.27), close to Kelmarsh. No SOC or power violation occurred in any of the 66,144 episode
runs.

![Figure 7](figures_stage5_second_site/fig7_second_site.png)

**Figure 7.** Penmanshiel. (a) Sealed 2023–2024: exceedance reduction against battery throughput for
every controller, neighbour forecast, with week-block 95% CIs. (b) Binary switch P (open) to graded
switch G (filled) in the development, validation and sealed periods.

### 3.10 Third site and upstream sensing (Hill of Towie, sealed 2025)

Hill of Towie (Scotland; 21 × 2.3 MW; DOI 10.5281/zenodo.20204946, CC-BY-4.0) [CITE: dataset]
provides a third, larger farm.
- **Design:** the control unit is the central turbine T10, and the other 20 turbines are forecast
  inputs. The split (development 2016–2023, validation 2024, sealed test 2025) was committed before
  any data was read. 2026 was excluded because a yaw-control trial switched turbine behaviour every
  50 minutes.
- **Development:** the upstream forecaster improved closed-loop control in 2021 but not in
  2022–2023, the years of a farm-wide blade retrofit. It improved control again in the 2024
  validation year.
- **Protocol:** it stated this mixed history before the freeze (SHA-256 `079185f1…`), and the
  hypotheses were not changed after any check.
- **Run:** the sealed run had no deviations. The upstream forecaster requires most of the farm to
  report, so the paired set is the 822 of 1,046 eligible episodes in which it was available
  (51 weeks).

**All six primary hypotheses are supported** (Table 4).

**Table 4.** Third-site primary tests, Holm-adjusted, n = 51 weeks. U = upstream-sensing
forecaster, S = the Stage 4/5 neighbour forecaster; U (kW) = 1,454.

| Test | Contrast | Mean difference [95% CI] | p (Holm) |
|---|---|---|---|
| U1: upstream lowers exceedance for G | G(U) − G(S) | −16.1 kW [−25.2, −7.3] | 2.5e−03 |
| U2: upstream lowers exceedance for the low-pass filter | LP(U) − LP(S) | −16.2 kW [−23.9, −9.4] | 4.0e−04 |
| U3: G reduces exceedance vs no battery | G(U) − none | −78.4 kW [−100.0, −58.0] (−5.4%) | 7.2e−09 |
| U4: G uses less throughput than P | G(U) − P(U) | −114.4 kWh [−139.5, −91.0] | 1.7e−09 |
| U5: G non-inferior to P (m = 14.5 kW) | G(U) − P(U) | −18.2 kW [−27.1, −9.3] | 1.1e−06 |
| U6: no material extra throughput (m = 19.6 kWh) | G(U) − G(S) | +5.9 kWh [−3.9, +16.0] | 2.5e−03 |

**Upstream sensing.** With identical controllers and battery, the upstream forecaster raises G's
reduction from 4.28% to 5.39% (+26%) and the low-pass filter's from 5.02% to 6.13%. Overall
forecast skill rises only from 0.180 to 0.184 (ramp correlation 0.27 → 0.28). The gain therefore
comes from better timing of ramps, which a pooled error score barely registers.

**Graded switch at a third site.** G again matches or beats P (−18.2 kW) with 36% less throughput.
With the weak Stage 2 forecast, the binary switch is marginally harmful (+0.83%, CI touching zero)
while G is not (−0.38%). With persistence, every skill-aware controller stays idle, whereas
unswitched stochastic MPC adds +0.66% exceedance. No safety violation occurred in 32,880 episode
runs. With a perfect forecast, the MPCs remove more than 99.5%.

### 3.11 Exploratory: control-aware training of the forecaster (Hill of Towie, development data)

Every forecaster in Sections 3.8–3.10 is trained to minimise squared error over all decisions, but
the battery is scored only on ramp exceedance.
- **Design.** We therefore re-trained the upstream forecaster U with a per-row weight
  1 + β·e_h(t), where e_h(t) = 1 if the 10-minute step ending at horizon h exceeds the 200 kW ramp
  reference. Features, hyperparameters and seeds were unchanged, so β = 0 is exactly U.
- **Data.** Every sealed year had already been opened, so this study uses development data only:
  β was tuned on 2021 (fit 2016–2020) and checked on 2022–2023 (fit 2016–2021).
- **Recorded in advance.** The design, the grid β ∈ {0, 1, 3, 10} and a selection rule were
  committed before any run (code: `publication_v2/stage7/`; record: `docs/STAGE7_DESIGN.md`).
  The rule required a gain in G's exceedance with at most 19.6 kWh extra throughput per episode.

**Primary criterion: null.** At β = 1, G's exceedance fell in both periods: −9.9 kW
[−17.3, −2.8] in 2021 and −7.0 kW [−11.5, −2.5] in 2022–2023. This raised the reduction from
6.25% to 7.12% and from 4.10% to 4.72%. However, throughput rose by 56 and 50 kWh per episode,
beyond the margin. Larger β was worse. Forecast skill *fell* (0.166 → 0.156; 0.133 → 0.115). The
binary switch P was made worse in both periods (+15.0 and +8.1 kW). The low-pass filter gained in
2021 only.

**Frontier (post hoc).** To test whether the gain was just "more battery", G was swept over its
saturation parameter with both forecasts on the same episodes (Figure 8).
- At equal throughput, the event-weighted curve lies above U's at low-to-moderate battery use in
  both periods, by up to about 0.7 percentage points.
- At the default setting it matches the exceedance of a more aggressive U controller with 14 kWh
  [1.9, 26.3] and 26 kWh [18.4, 34.3] less throughput.
- At high aggressiveness the advantage disappears.

We treat these results as hypothesis-generating. The analysis was added after the check results
were seen, and it uses no sealed data.

![Figure 8](figures_stage7_control_aware/fig8_control_aware_frontier.png)

**Figure 8.** Hill of Towie development data: the graded controller's exceedance reduction against
battery throughput, swept over the graded-weight saturation, with the Stage 6 upstream forecast
(black) and the event-weighted forecast β = 1 (blue). (a) 2021, the tuning year. (b) 2022–2023, the
check years. The open circles mark the frozen default setting. Exploratory and post hoc.

## 4. Discussion

**When does forecast-driven storage control pay?** The confirmatory results support a simple
operational rule. Optimise the battery against forecasts only when there is verified, recent
evidence that the forecast beats persistence, and otherwise do nothing or use a simple rule. Above
the break-even quality, scenario-based stochastic MPC gives almost all of the achievable ramp
reduction at substantially lower cycling than margin-based MPC. Below it, every forecast-driven
optimiser we tested is either marginal or harmful. A heuristic is then the better choice. The
contribution of the switch is to make this rule automatic and auditable: its decision is computed
only from released residuals, so it is causal by construction.

**Cost of the switch.** The switch is a hedge. With good forecasts it costs about 9 kW of exceedance
per scenario (under 1% of U), because the pooled skill estimate occasionally falls below the
threshold early in an episode. Without skill it prevents harm of up to 38% of U. Its value is
asymmetric because the downside of acting on a misleading forecast (amplifying ramps) is much
larger than the upside of acting on a marginally skilful one.

**Why MAE is not enough.** Forecasters with similar MAE produced opposite control outcomes. The
oracle forecasts carry information about future ramps, whereas the causal forecasters in this
simulator do not: their errors are largest exactly when ramps occur. The pooled level-MSE skill
score used by the switch is therefore conservative. It detects the absence of skill reliably, but
it does not measure ramp skill directly. A ramp-specific skill score is a natural refinement
[CITE: ramp forecasting evaluation].

**Uncertainty quantification.** Marginally valid intervals are not enough for multi-step control.
The 12–16-point gap between marginal and joint coverage means that a controller treating the six
intervals as a joint uncertainty set is systematically under-hedged. The scenario controller
mitigates this partly by optimising expected exceedance rather than worst-case bounds. Joint or
trajectory-level conformal methods would be a principled next step [CITE: multi-horizon /
conformal time-series methods].

**Practical meaning of the margins.** The 10% (H2b) and 5% (H3) margins correspond to about 148
and 74 kW of summed ramp excess per 8-hour episode. That is small relative to the 1,484 kW
uncontrolled level, and well below a single large ramp event. H2b also holds at 5%, so the
efficiency conclusion does not rest on the margin change disclosed in the protocol.

**Efficiency, not maximum reduction.** The two real-data studies change what the proposed approach
should be claimed to do. With SCADA-only forecasts (skill ≈ 0.15), no controller removes more than
about 7% of exceedance. Within that regime the controllers trade reduction against battery use. Adaptive
MPC buys the largest reduction with the most cycling. The graded switch sits at the efficient end of
the trade-off: it gives the binary switch's reduction at half its throughput, at two sites, without
re-tuning. That the graded low-pass filter is equally efficient shows that the contribution is the
causal skill weight, which can be placed in front of any dispatch rule, rather than the specific
optimiser. A strong forecast-driven low-pass filter should be a standard baseline in this literature.
The perfect-forecast results show where the larger gains lie: better ramp forecasts, for example from
NWP, lidar or upstream measurements [CITE: ramp forecasting with NWP / lidar], would let the optimiser
remove most exceedance, which the filter cannot.

**Relation to prior work.** Battery-based ramp-rate control and MPC for wind–storage systems are
established [CITE: wind–BESS ramp control; MPC for storage]. Conformal prediction for energy
forecasting is growing [CITE]. To our knowledge, the combination evaluated here has not been
tested under a pre-registered, held-out protocol: a causal forecast-skill switch in front of
stochastic MPC, assessed with explicit no-harm hypotheses. This claim must be checked against
the literature before submission [CITE: closest related work].

## 5. Limitations

- The large effects are synthetic. Real-data confirmation covers three UK wind farms (Kelmarsh,
  Penmanshiel and Hill of Towie), with one turbine as the control unit at each and SCADA-only
  forecasts. There, the benefit is small (−3.2% to −5.4%) because the forecasts have little ramp
  skill. Other regions, farm-level control, and forecasts using NWP, lidar or neighbouring farms
  remain to be tested.
- The control-aware training study (Section 3.11) is exploratory. It failed its pre-recorded
  throughput criterion, its frontier analysis is post hoc, it used development data from one site,
  and it has no sealed confirmation [CITE: decision-focused / cost-sensitive forecasting for
  control].
- The upstream forecaster needs most turbines to report. It was available in 79% of eligible
  sealed episodes, and a fallback for missing inputs was not tested. Its closed-loop benefit was
  absent in one of three pre-freeze periods (2022–2023). Lead times inside a 3 km farm are only
  about 1–4 minutes.
- The graded-switch end points and the low-pass baseline were designed after the Kelmarsh sealed
  test had been seen, and were confirmed only at Penmanshiel. The graded controller was not run on
  the sealed Kelmarsh years. The low-pass comparisons and the economic view are secondary or
  post-hoc, and the cost assumptions are illustrative.
- The 10-minute decision structure represents a dispatch-scheduling layer, not second-scale
  ramp-rate control, which can act within an interval without forecasts.
- The skilful conditions are privileged oracles. The causal forecasters studied have little skill
  against this generator, whose fronts are unpredictable jumps.
- Oracle errors are random walks, which favours the independent-increments ablation by construction.
- The Gaussian scenario shape and comonotone dependence are assumptions. Conformal guarantees are
  marginal and assume exchangeability, which time series violate.
- The battery, turbine and ramp-limit parameters are illustrative. Battery degradation is
  represented only through throughput.
- The H2b margin was informed by development data (disclosed). In the real-data study, the
  sealed files required a post-freeze loader fix before any outcome was computed (disclosed).

## 6. Reproducibility statement

The code (Python 3.12.5, NumPy 2.5.4, SciPy 1.18.1/HiGHS), the frozen protocol (tag
`stage33-protocol-frozen`), the development notes, a counterfactual leakage test suite
(301 tests) and SHA-256-checksummed results are provided. One command reproduces each stage; the
computation is deterministic, and a re-run from a clean commit reproduced the development results
exactly.

**Deviations from the protocol.** The confirmatory run was interrupted once by an operating-system
restart (D1). It was resumed with the identical command from a clean checkout of the frozen commit,
and the runner verified the protocol hash and the commit. Completed conditions were kept and no
results were inspected before the resume. Operating-system standby also suspended the run several
times (D2). Outcomes are unaffected because the computation is deterministic, but the wall-clock
timing of a few decisions is inflated, so computation time is reported only as the median and 95th
percentile. The full deviation log is released with the results
(`publication_v2/stage33/results/confirmatory_v1/DEVIATIONS.md`).

The Kelmarsh run had the loader deviation described in Section 3.8. The Penmanshiel run (tag
`stage5-protocol-frozen`, commit `1fa4b9c`) ran once with no deviations; its run record, including
the SHA-256 of every output, is in `publication_v2/stage5/results/penmanshiel_sealed/run_record/`.
The Hill of Towie run (tag `stage6-protocol-frozen`, commit `9f4ac5b`) ran once with no deviations;
its run record is in `publication_v2/stage6/results/hot_sealed_2025/run_record/`.
The exploratory Stage 7 study used development data only. Its design, selection rule and every
decision were committed before the corresponding run, and its aggregate results are in
`publication_v2/stage7/results/`.
