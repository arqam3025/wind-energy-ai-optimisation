# Chapter 2: Related work (DRAFT, to be rewritten by the author)

> **For the author:**
> - This is a structural draft. Rewrite every paragraph in your own words before it goes into the
>   thesis or a paper.
> - Every `[CITE: …]` is a placeholder. The "candidate" links come from web searches, and their
>   abstracts were not checked in full. Read each source, confirm it says what the sentence claims,
>   and replace the placeholder with a proper reference. Remove any claim you cannot support.
> - Do not compare numbers from other papers directly with ours. They use different sites, metrics
>   and baselines.
> - Search Google Scholar before keeping any "no previous study …" sentence.

## 2.1 Wind power variability and ramp-rate requirements

Wind power output changes with the wind, and sudden increases or decreases ("ramps") are hard for
the grid to balance. Several system operators therefore limit how fast a plant's output may change,
usually as a fraction of rated power per minute or per interval [CITE: grid codes with ramp-rate
limits for wind or solar plants]. A plant can meet such a limit by curtailing output or by pairing
the generator with energy storage, which absorbs rapid rises and covers rapid falls [CITE: review of
storage for wind power smoothing].

This thesis uses a 200 kW per 10-minute reference for a single 2.05–2.3 MW turbine. This is an
illustrative dispatch-layer limit, not a specific grid code. It sets the ramp exceedance that every
controller is scored on.

## 2.2 Filter-based battery smoothing

The most widely used control approach passes the measured power through a low-pass filter and uses
the battery to supply the difference between raw and filtered output [CITE: review of BESS
smoothing control strategies; candidate: https://www.scribd.com/document/847333305/desiqueira2021].
The approach is simple and needs no forecast.

Its known drawbacks are:
- **Over-smoothing:** it smooths fluctuations the grid does not penalise, which moves more energy
  through the battery than needed and speeds degradation [CITE: cycling degradation under filter
  control; candidate: https://academica-e.unavarra.es/server/api/core/bitstreams/c9d6321c-9bfc-46cc-aeca-d7ec2e607115/content].
- **State-of-charge drift:** variants add state-of-charge feedback or change the filter time
  constant [CITE: SOC-optimising BESS control for wind farms, IET Renewable Power Generation 2015;
  candidate: https://ietresearch.onlinelibrary.wiley.com/doi/10.1049/iet-rpg.2014.0202]. Others
  replace the filter, for example with Savitzky–Golay or decomposition-based methods
  [CITE: alternative filters for PV/wind smoothing].

Filter-based control is the industry baseline in this thesis (Stage 5). It is compared with
forecast-based control on the same episodes, with battery throughput as a primary outcome.

## 2.3 Model predictive control for ramp-rate control

Model predictive control (MPC) plans the battery's charge and discharge over a future horizon,
using a forecast, and applies only the first step before re-planning. Applying it to wind power
smoothing and ramp-rate control with batteries is well established:
- early formulations using wind power predictions [CITE: MPC approach to wind power smoothing with
  battery storage; candidate: https://www.sciencedirect.com/science/article/abs/pii/S0960148109005175];
- formulations with nonlinear battery models [CITE: candidate: https://ieeexplore.ieee.org/document/7244572/];
- formulations targeting a required ramp rate for a wind farm [CITE: MPC-based ramp-rate control
  strategy with BESS for wind farms; candidate: https://ieeexplore.ieee.org/document/8472747/];
- convex-optimisation formulations that keep power gradients low [CITE: candidate:
  https://web.stanford.edu/~boyd/papers/pdf/wind_gradients_cvx.pdf].

Reviews identify MPC as the main approach when predictions are available [CITE: review of BESS
control for wind power smoothing].

Two features of this literature motivate the thesis.
- **Mostly simulation.** Most studies evaluate one controller in simulation or on one site, with a
  forecast that is assumed to be good or is not evaluated separately from the controller.
- **Simpler rules sometimes win.** Some work reports that a simple rule using the current forecast
  and state of charge can need less storage than full MPC [CITE: candidate:
  https://ieeexplore.ieee.org/document/6580876].

To our knowledge, no study has measured how much of MPC's benefit survives when the perfect
forecast is replaced by a realistic one on real data. Stages 3–6 measure exactly this.

## 2.4 Control under forecast uncertainty

Forecast errors limit what any forecast-driven controller can achieve.

**Existing approaches:**
- **Robust and tube-based MPC** tighten constraints to hedge against bounded errors [CITE: candidate:
  https://arxiv.org/pdf/2104.04819].
- **Scenario-based or stochastic MPC** optimises over sampled forecast scenarios
  [CITE: stochastic MPC for energy storage].
- **Tail-risk formulations** target rare large errors [CITE: candidate:
  https://www.mdpi.com/2313-0105/12/11/448].
- **Sensitivity to battery speed:** studies of storage under uncertain forecasts report that the
  loss from forecast error depends on how fast the battery is [CITE: candidate:
  https://arxiv.org/pdf/1903.06132].

**Gap:** these approaches make the controller *more cautious*, but they do not ask whether the
forecast is worth using at all. A forecast no better than persistence can make MPC worse than doing
nothing.

**This thesis:** the skill switch (Stage 3) measures forecast skill online from released residuals
and stops the optimiser when skill is too low. The graded switch (Stage 5) scales the action
continuously with skill.

**Uncertainty quantification.** Split-conformal prediction gives distribution-free prediction
intervals [CITE: conformal prediction foundations] and has been applied to time series and energy
forecasting [CITE: conformal prediction for time series / energy]. Its guarantee is marginal and
assumes exchangeability, which time series violate. This thesis uses rolling conformal intervals
for the scenario MPC and reports this limitation.

## 2.5 Very-short-term forecasting from neighbouring turbines

Turbines upwind of a target turbine see gusts and lulls a few minutes earlier, so their SCADA
signals carry information about the target's near future.

**Existing approaches:**
- Graph attention networks with temporal convolution [CITE: GAT-TCN key-node method; candidate:
  https://doi.org/10.3390/en19071710].
- Dynamic graph fusion [CITE: candidate: https://www.mdpi.com/2071-1050/18/17/9114].
- Spatio-temporal graph neural networks on offshore SCADA [CITE: candidate:
  https://wes.copernicus.org/articles/10/1137/2025/].
- Wake-aware Transformers that use wind-direction-referenced geometry [CITE: candidate:
  https://www.sciencedirect.com/science/article/pii/S2666546826000418].
- Flow reconstruction from SCADA and radar [CITE: candidate:
  https://www.researchgate.net/publication/345337950_Wind_farm_flow_reconstruction_and_prediction_from_high_frequency_SCADA_Data].

**Gap:** these models are evaluated by forecast error (MAE, RMSE), not by the closed-loop benefit
they give a controller.

**This thesis:** Stage 6 uses a deliberately simple and interpretable forecaster. It weights each
turbine by how directly it lies upwind and passes the weighted features to LightGBM. It is
evaluated in closed loop under a pre-registered test. Forecast skill rose only from 0.180 to
0.184, yet the controller removed 26% more ramp exceedance. This suggests that error-based
evaluation can understate a forecast's value for control.

## 2.6 Ramp-event forecasting

A separate body of work forecasts ramp *events* rather than power levels.

**Existing approaches:**
- Support vector machines for rare ramp events [CITE: candidate:
  https://uol.de/f/2/dept/informatik/ag/ui/publications/KTS14-HAIS-2014.pdf].
- Comparisons of online ramp-detection methods [CITE: candidate:
  https://ams.confex.com/ams/106ANNUAL/mediafile/Handout/Paper478259/Wind_Power_Ramps_Online_Detection_Intercomparison.pdf].
- Auxiliary ramp-classification heads with class-weighted losses [CITE: candidate:
  https://www.mdpi.com/1996-1073/19/23/5708].
- Losses that penalise errors in the direction of a ramp [CITE: candidate:
  https://doi.org/10.3390/en19163794].

**Gap:** these studies show that ramp-focused training improves ramp *prediction*. They do not
connect the forecast to a storage controller, so it is unknown which controllers benefit.

**This thesis:** Stage 7 does that test.

## 2.7 Decision-focused learning

Decision-focused (or "predict-then-optimise") learning trains a forecaster to minimise the cost of
the decisions made with it, rather than its statistical error [CITE: decision-focused learning
survey; candidate: https://arxiv.org/pdf/2307.13565].

**Applications to storage, mostly price-driven arbitrage and bidding:**
- [CITE: candidate: https://ieeexplore.ieee.org/abstract/document/11050194/]
- [CITE: candidate: https://ieeexplore.ieee.org/document/11660392/]
- [CITE: candidate: https://arxiv.org/pdf/2305.00362]
- [CITE: candidate: https://arxiv.org/pdf/2505.01551]

**Applications to wind power forecasting for energy-system operation:** [CITE: end-to-end wind power
forecasting that optimises the energy system, Electric Power Systems Research 2023 (verify);
candidate: https://orbi.umons.ac.be/bitstream/20.500.12907/51251/1/2024249222.pdf].

**Reported limitation:** solving the optimisation problem inside training is computationally
expensive, and some losses are limited to linear models [CITE: as above].

**This thesis:** Stage 7 takes a lightweight route. It does not differentiate through the
controller. Instead it up-weights the training examples in which a ramp breaks the grid limit,
which are the examples the controller is scored on. The forecaster stays a standard LightGBM model.

**Result (exploratory):** the re-weighted forecaster had *lower* error-based skill, but it shifted
the graded controller's reduction-versus-throughput frontier upward in two separate development
periods. The binary switch was harmed by it. The result is exploratory: its pre-recorded primary
criterion was not met, and its frontier analysis was post hoc.

## 2.8 Open SCADA datasets and reproducibility

Open SCADA datasets have made real-data wind research reproducible:
- Kelmarsh and Penmanshiel, both released by Cubico [CITE: Kelmarsh dataset; CITE: Penmanshiel
  dataset, DOI 10.5281/zenodo.5946808].
- Hill of Towie, released by RES on behalf of TRIG [CITE: Hill of Towie dataset, DOI
  10.5281/zenodo.20204946].
- Catalogues of open wind datasets also exist [CITE: review of open wind datasets, Wind Energy 2022 (verify)].

Pre-registration, where hypotheses and analyses are frozen before the test data is opened, is
standard in clinical research [CITE: pre-registration in science] but rare in energy-systems
machine learning.

This thesis pre-registers each real-data test, records each protocol's SHA-256, and reports
negative results.

## 2.9 Research gap and positioning

| Theme | Established in the literature | Gap | Addressed in this thesis |
|---|---|---|---|
| MPC for ramp control | MPC with forecasts smooths wind output | Mostly simulation; forecast quality assumed | Measured on 3 real farms with persistence, weak, realistic and perfect forecasts (Stages 3–6) |
| Forecast uncertainty | Robust, stochastic and tail-aware MPC | No test of forecasts without skill | Skill switch (Stage 3); graded switch (Stage 5) |
| Industry baseline | Low-pass filters with SOC feedback | Few real-data comparisons with MPC that report wear | Filter vs MPC with throughput as a primary outcome (Stage 5) |
| Spatial forecasting | Graph and Transformer models on SCADA | Judged by error, not control | Upstream forecaster judged in closed loop (Stage 6) |
| Ramp-focused training | Weighted and direction-aware losses | Not connected to storage control | Event-weighted training tested with two controllers (Stage 7, exploratory) |
| Decision-focused learning | Mostly price arbitrage; computationally heavy | Little work on ramp control | Lightweight weighting approach (Stage 7, exploratory) |
| Method | Tuned and tested on the same data | Little pre-registration | Frozen protocols, sealed test years, negative results reported |

**Research questions** (link these to Chapter 1):
1. How much of forecast-driven battery control's simulated benefit survives with realistic forecasts
   on real wind farms?
2. Can a controller that measures forecast skill online avoid harm when forecasts fail, and keep
   the benefit with less battery wear?
3. Does a better forecast for control mean a lower forecast error, or can the two diverge?

**[AUTHOR]:** write a closing paragraph in your own words that states the gap this thesis fills.
