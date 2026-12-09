"""Stage 7 (EXPLORATORY): exceedance-event-weighted training of the upstream forecaster (design B).

Every Stage 6 forecaster minimises squared error over all decisions. The battery is scored only on
ramp exceedance, so design B gives more weight to training rows in which the 10-minute step ending
at the forecast horizon breaks the grid ramp reference (200 kW, as in every earlier stage):

    event_h(t)  = 1[ |P(t+h) - P(t+h-10 min)| > 200 kW ]      (P(t+h-10) = P(t) for h = 10)
    weight_h(t) = 1 + beta * event_h(t)

beta = 0 is exactly the Stage 6 upstream forecaster. Features, LightGBM settings and seeds are
unchanged; only the per-row training weight differs. See docs/STAGE7_DESIGN.md.

Stages (no sealed data: every sealed year has already been opened)
    tune    fit 2016-2020, evaluate 2021       choose beta from the grid
    check   fit 2016-2021, evaluate 2022-2023  the chosen beta, fixed in a commit beforehand

Usage:  python -m publication_v2.stage7.experiment --stage tune --out <dir>
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import lightgbm
import numpy as np
import pandas as pd

from publication_v2.stage4 import experiment as s4
from publication_v2.stage4.features import LABELS
from publication_v2.stage6 import experiment as s6
from publication_v2.stage6 import hill_of_towie as h
from publication_v2.stage6.features import DELTA_LABELS, STAGE6_FEATURES, build_stage6

RAMP_REFERENCE_KW = 200.0
BETAS = (1.0, 3.0, 10.0)
STAGES = {
    'tune': ((2016, 2017, 2018, 2019, 2020), (2021,)),
    'check': ((2016, 2017, 2018, 2019, 2020, 2021), (2022, 2023)),
}
ALLOW = ('development',)


def name(beta: float) -> str:
    return f'event_b{beta:g}'


def event_indicator(table: pd.DataFrame) -> np.ndarray:
    """(rows, horizons) 0/1: the 10-minute step ending at each horizon exceeds the ramp reference."""
    levels = np.column_stack([table['power_kw'].to_numpy()] + [table[label].to_numpy() for label in LABELS])
    steps = np.abs(np.diff(levels, axis=1))
    return (steps > RAMP_REFERENCE_KW).astype(float)


def weights(table: pd.DataFrame, beta: float) -> np.ndarray:
    return 1.0 + beta * event_indicator(table)


def fit_weighted(train: pd.DataFrame, evaluation: pd.DataFrame, beta: float) -> np.ndarray:
    ok_train = train.dropna(subset=STAGE6_FEATURES + LABELS)
    x, w = ok_train[STAGE6_FEATURES].to_numpy(), weights(ok_train, beta)
    models = [lightgbm.LGBMRegressor(**s4.LGBM).fit(x, ok_train[label].to_numpy(), sample_weight=w[:, i])
              for i, label in enumerate(LABELS)]
    pred = np.full((len(evaluation), len(LABELS)), np.nan)
    ok = evaluation[STAGE6_FEATURES].notna().all(axis=1).to_numpy()
    xe = evaluation.loc[ok, STAGE6_FEATURES].to_numpy()
    pred[ok] = np.clip(np.column_stack([m.predict(xe) for m in models]), 0.0, h.RATED_KW)
    return pred


def prepare(out: Path, stage: str, betas=BETAS) -> dict:
    fit_years, eval_years = STAGES[stage]
    started = time.time()
    train = build_stage6(h.load_years(fit_years, allow=ALLOW))
    evaluation = build_stage6(h.load_years(eval_years, allow=ALLOW))
    predictions = {'persistence': np.full((len(evaluation), len(LABELS)), np.nan)}
    ok = evaluation[STAGE6_FEATURES].notna().all(axis=1).to_numpy()
    predictions['persistence'][ok] = np.repeat(evaluation.loc[ok, ['power_kw']].to_numpy(), len(LABELS), axis=1)
    predictions['upstream'] = s6._forecast(train, evaluation, STAGE6_FEATURES, LABELS)
    predictions['upstream_delta'] = s6._forecast(train, evaluation, STAGE6_FEATURES, DELTA_LABELS, delta=True)
    for beta in betas:
        predictions[name(beta)] = fit_weighted(train, evaluation, beta)
    predictions['perfect'] = evaluation[LABELS].to_numpy()  # PRIVILEGED reference
    out.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out / 'series.npz', times=evaluation.index.as_unit('ns').asi8,
                        realised=evaluation['power_kw'].to_numpy(), **{f'pred_{k}': v for k, v in predictions.items()})
    events = event_indicator(train.dropna(subset=STAGE6_FEATURES + LABELS))
    meta = {'site': 'hill_of_towie', 'stage': stage, 'status': 'EXPLORATORY', 'target_turbine': h.TARGET,
            'fit_years': fit_years, 'eval_years': eval_years, 'betas': list(betas),
            'ramp_reference_kw': RAMP_REFERENCE_KW, 'forecasts': list(predictions),
            'training_event_rate_per_horizon': [round(float(v), 4) for v in events.mean(axis=0)],
            'versions': {'lightgbm': lightgbm.__version__, 'numpy': np.__version__, 'pandas': pd.__version__},
            'seconds': round(time.time() - started, 1)}
    (out / 'prepare.json').write_text(json.dumps(meta, indent=1) + '\n', encoding='utf-8')
    return meta


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--stage', choices=tuple(STAGES), required=True)
    parser.add_argument('--betas', type=float, nargs='+', default=list(BETAS))
    args = parser.parse_args(argv)
    if not (args.out / 'series.npz').exists():
        print(prepare(args.out, args.stage, tuple(args.betas)))
    from publication_v2.stage4.analysis import forecast_skill, render_skill
    print(render_skill(forecast_skill(args.out)))


if __name__ == '__main__':
    main()
