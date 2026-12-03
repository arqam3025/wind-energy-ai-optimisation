"""Stage 6 experiment: forecasters and closed-loop controllers at Hill of Towie (turbine T10).

Stages (roles from docs/DATA_ADMISSION_HILL_OF_TOWIE.md)
    development   fit 2016–2020, evaluate 2021  (design and model selection)
    development2  fit 2016–2021, evaluate 2022–2023  (second development check; AeroUp roll-out years)
    validation    fit 2016–2023, evaluate 2024  (one pre-freeze defect check)
    sealed        fit 2016–2023, evaluate 2025  (frozen Stage 6 protocol only)

Forecasts (all six horizons, issued at every decision time with complete inputs)
    persistence       no skill (the released value now)
    lightgbm          Stage 2 contract: 14 target-only features
    lightgbm_spatial  the Stage 4/5 method: Stage 2 features + the 5 nearest turbines
    upstream          Stage 6: Stage 2 + direction-aware upstream + farm-state features, level targets
    upstream_delta    Stage 6: the same features, ramp (change) targets; forecast = y(t) + change
    perfect           privileged upper bound

The output directory has the Stage 4 layout (``series.npz`` + ``prepare.json``), so the Stage 4
closed loop, analysis and forecast-skill code run unchanged; ``load_series`` returns every forecast.
"""

from __future__ import annotations

import argparse
import json
import os
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import lightgbm
import numpy as np
import pandas as pd

from publication_v2.stage4 import experiment as s4
from publication_v2.stage4.closed_loop import STEPS, Series, run_episode
from publication_v2.stage4.features import FEATURES, LABELS
from publication_v2.stage5.experiment import REGISTRY

from . import hill_of_towie as h
from .features import DELTA_LABELS, STAGE6_FEATURES, build_stage6

STAGES = {
    'development': ((2016, 2017, 2018, 2019, 2020), (2021,), ('development',)),
    'development2': ((2016, 2017, 2018, 2019, 2020, 2021), (2022, 2023), ('development',)),
    'validation': (tuple(range(2016, 2024)), (2024,), ('development', 'validation')),
    'sealed': (tuple(range(2016, 2024)), (2025,), ('development', 'sealed_test')),
}
FORECASTS = ('persistence', 'lightgbm', 'lightgbm_spatial', 'upstream', 'upstream_delta', 'perfect')
NEAREST = 5
CONTROLLERS = ('uncontrolled', 'heuristic', 'adaptive', 'stochastic', 'stochastic_skill', 'graded_mpc',
               'lowpass_fast', 'graded_lowpass')
_SERIES: dict[str, Series] = {}


def nearest_neighbours(target: str = h.TARGET, k: int = NEAREST) -> list[str]:
    return list(h.geometry().drop(index=target).sort_values('distance_m').index[:k])


def spatial_table(signals: dict, target: str = h.TARGET) -> pd.DataFrame:
    """Stage 4/5 neighbour features generalised to the k nearest turbines (the previous best method)."""
    table = build_stage6(signals, target)[FEATURES + LABELS]
    power, wind = signals['power_kw'].clip(lower=0.0), signals['wind_ms']
    for i, t in enumerate(nearest_neighbours(target)):
        p, w = power[t], wind[t]
        table[f'n{i}_p'], table[f'n{i}_dp'], table[f'n{i}_dp3'] = p, p - p.shift(1), p - p.shift(3)
        table[f'n{i}_w'], table[f'n{i}_dw'] = w, w - w.shift(1)
    return table


def _fit(x: np.ndarray, targets: np.ndarray) -> list:
    return [lightgbm.LGBMRegressor(**s4.LGBM).fit(x, targets[:, i]) for i in range(targets.shape[1])]


def _predict(models, x: np.ndarray) -> np.ndarray:
    return np.column_stack([m.predict(x) for m in models])


def _forecast(train: pd.DataFrame, evaluation: pd.DataFrame, columns, targets, *, delta=False) -> np.ndarray:
    ok_train = train.dropna(subset=list(columns) + list(targets))
    models = _fit(ok_train[columns].to_numpy(), ok_train[targets].to_numpy())
    pred = np.full((len(evaluation), len(LABELS)), np.nan)
    ok = evaluation[columns].notna().all(axis=1).to_numpy()
    values = _predict(models, evaluation.loc[ok, columns].to_numpy())
    if delta:
        values = evaluation.loc[ok, 'power_kw'].to_numpy()[:, None] + values
    pred[ok] = np.clip(values, 0.0, h.RATED_KW)
    return pred


def prepare(out: Path, stage: str = 'development', *, sealed_opt_in: bool = False) -> dict:
    fit_years, eval_years, allow = STAGES[stage]
    if stage == 'sealed' and not sealed_opt_in:
        raise PermissionError('The sealed test may only be opened by the frozen Stage 6 protocol runner')
    started = time.time()
    fit, ev = h.load_years(fit_years, allow=allow), h.load_years(eval_years, allow=allow)
    train, evaluation = build_stage6(fit), build_stage6(ev)
    s_train, s_eval = spatial_table(fit), spatial_table(ev)
    spatial_columns = [c for c in s_train.columns if c not in LABELS]
    predictions = {name: np.full((len(evaluation), len(LABELS)), np.nan) for name in FORECASTS}
    ok = evaluation[FEATURES].notna().all(axis=1).to_numpy()
    predictions['persistence'][ok] = np.repeat(evaluation.loc[ok, ['power_kw']].to_numpy(), len(LABELS), axis=1)
    predictions['lightgbm'] = _forecast(train, evaluation, FEATURES, LABELS)
    predictions['lightgbm_spatial'] = _forecast(s_train, s_eval, spatial_columns, LABELS)
    predictions['upstream'] = _forecast(train, evaluation, STAGE6_FEATURES, LABELS)
    predictions['upstream_delta'] = _forecast(train, evaluation, STAGE6_FEATURES, DELTA_LABELS, delta=True)
    predictions['perfect'] = evaluation[LABELS].to_numpy()  # PRIVILEGED reference
    out.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(out / 'series.npz', times=evaluation.index.as_unit('ns').asi8,
                        realised=evaluation['power_kw'].to_numpy(), **{f'pred_{k}': v for k, v in predictions.items()})
    meta = {'site': 'hill_of_towie', 'stage': stage, 'target_turbine': h.TARGET, 'fit_years': fit_years,
            'eval_years': eval_years, 'nearest_neighbours': nearest_neighbours(), 'forecasts': FORECASTS,
            'training_rows': int(len(train.dropna(subset=STAGE6_FEATURES + LABELS))),
            'versions': {'lightgbm': lightgbm.__version__, 'numpy': np.__version__, 'pandas': pd.__version__},
            'seconds': round(time.time() - started, 1)}
    (out / 'prepare.json').write_text(json.dumps(meta, indent=1) + '\n', encoding='utf-8')
    return meta


def load_series(out: Path) -> dict:
    data = np.load(out / 'series.npz')
    times = pd.DatetimeIndex(pd.to_datetime(data['times'], unit='ns', utc=True))
    names = [k[5:] for k in data.files if k.startswith('pred_')]
    return {name: Series(times, data['realised'], data[f'pred_{name}'], name) for name in names}


def _init(out):
    _SERIES.update(load_series(Path(out)))


def _task(args):
    forecast, k0, controller = args
    if controller in REGISTRY:
        decider, config = REGISTRY[controller]
        return run_episode(_SERIES[forecast], k0, controller, decider=decider, decider_config=config)
    return run_episode(_SERIES[forecast], k0, controller)


def run(out: Path, *, controllers=CONTROLLERS, forecasts=None, stride: int = 1, workers: int | None = None) -> dict:
    series = load_series(out)
    forecasts = tuple(forecasts or series)
    sets = {name: set(s4.episode_starts(series[name])[0]) for name in forecasts}
    common = sorted(set.intersection(*sets.values()))[::stride]
    tasks = [(f, k0, c) for f in forecasts for k0 in common for c in controllers]
    started = time.time()
    with ProcessPoolExecutor(workers or max(1, (os.cpu_count() or 2) - 1), initializer=_init,
                             initargs=(str(out),)) as pool:
        results = list(pool.map(_task, tasks, chunksize=4))
    record = {'episodes': len(common), 'eligible_per_forecast': {k: len(v) for k, v in sets.items()},
              'stride': stride, 'steps': STEPS, 'seconds': time.time() - started, 'results': results}
    (out / f'results_stride{stride}.json').write_text(json.dumps(record) + '\n', encoding='utf-8')
    return record


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--stage', choices=('development', 'development2', 'validation'), default='development')
    parser.add_argument('--stride', type=int, default=1)
    parser.add_argument('--skip-run', action='store_true', help='only fit forecasters and report forecast skill')
    args = parser.parse_args(argv)
    if not (args.out / 'series.npz').exists():
        print(prepare(args.out, args.stage))
    from publication_v2.stage4.analysis import forecast_skill, render_skill
    print(render_skill(forecast_skill(args.out)))
    if not args.skip_run:
        print(s4.summarise(run(args.out, stride=args.stride)))


if __name__ == '__main__':
    main()
