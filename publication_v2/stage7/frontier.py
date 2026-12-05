"""Stage 7 (EXPLORATORY, POST HOC): reduction-versus-throughput frontier for the graded controller.

Question: is the extra ramp reduction from the event-weighted forecaster (beta = 1) cheaper or dearer
per kWh of battery throughput than simply running the graded controller more aggressively with the
Stage 6 upstream forecast U?

The graded weight is w = clip(skill / skill_full, 0, 1); a smaller ``skill_full`` makes G more
aggressive (at the limit, w = 1 is unswitched stochastic MPC). The same grid is run for both
forecasts on the same episodes, which gives two frontiers. This analysis was added after the check
results were seen and is labelled post hoc.

Usage:  python -m publication_v2.stage7.frontier --out <run dir containing series.npz>
"""

from __future__ import annotations

import argparse
import json
import os
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from publication_v2.stage4 import experiment as s4
from publication_v2.stage4.analysis import EXC, THR, block_ci, descriptive, index
from publication_v2.stage4.closed_loop import run_episode
from publication_v2.stage5.switches import GradedConfig, decide_graded_mpc
from publication_v2.stage6 import experiment as s6
from publication_v2.stage33.controller import StochasticMPCConfig

SKILL_FULL = (0.05, 0.10, 0.15, 0.20, 0.30, 0.45, 0.60, 1.00)
FORECASTS = ('upstream', 'event_b1')
DEFAULT = 0.30


def label(skill_full: float) -> str:
    return f'graded_s{skill_full:.2f}'


CONFIGS = {label(s): GradedConfig(base=StochasticMPCConfig(), skill_full=s) for s in SKILL_FULL}
_SERIES = {}


def _init(out):
    _SERIES.update(s6.load_series(Path(out)))


def _task(args):
    forecast, k0, controller = args
    if controller == 'uncontrolled':
        return run_episode(_SERIES[forecast], k0, controller)
    return run_episode(_SERIES[forecast], k0, controller, decider=decide_graded_mpc, decider_config=CONFIGS[controller])


def interpolate(curve, throughput):
    """Reduction (%) of a frontier at a given throughput, linear between grid points; None outside."""
    pts = sorted(curve)
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    if not xs[0] <= throughput <= xs[-1]:
        return None
    return float(np.interp(throughput, xs, ys))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--workers', type=int, default=None)
    args = parser.parse_args(argv)
    series = s6.load_series(args.out)
    sets = [set(s4.episode_starts(series[f])[0]) for f in FORECASTS]
    common = sorted(set.intersection(*sets))
    controllers = ('uncontrolled',) + tuple(CONFIGS)
    tasks = [(f, k0, c) for f in FORECASTS for k0 in common for c in controllers]
    started = time.time()
    with ProcessPoolExecutor(args.workers or max(1, (os.cpu_count() or 2) - 1), initializer=_init,
                             initargs=(str(args.out),)) as pool:
        results = list(pool.map(_task, tasks, chunksize=4))
    rows = descriptive(results)
    table = index(results)
    curves = {f: [(r['throughput_kwh'], -r['change_vs_uncontrolled_pct'], r['controller']) for r in rows
                  if r['forecast'] == f and r['controller'] != 'uncontrolled'] for f in FORECASTS}

    # beta = 1 at the default setting versus the U frontier at the same throughput
    b1 = next(p for p in curves['event_b1'] if p[2] == label(DEFAULT))
    u_at_b1 = interpolate([p[:2] for p in curves['upstream']], b1[0])
    nearest = min(curves['upstream'], key=lambda p: abs(p[0] - b1[0]))
    matched = {'u_setting': nearest[2], 'u_throughput_kwh': nearest[0], 'b1_throughput_kwh': b1[0],
               }
    left, right = table[('event_b1', label(DEFAULT))], table[('upstream', nearest[2])]
    keys = sorted(set(left) & set(right))
    for metric, key in ((EXC, 'exceedance'), (THR, 'throughput')):
        diff = np.array([left[k]['metrics'][metric] - right[k]['metrics'][metric] for k in keys])
        weeks = np.array([str(np.datetime64(k[:10], 'W')) for k in keys])
        matched[key] = {'mean': float(diff.mean()), 'ci95': list(block_ci(diff, weeks))}
    summary = {'status': 'EXPLORATORY, POST HOC', 'episodes': len(common), 'skill_full_grid': SKILL_FULL,
               'curves': {f: [{'setting': c, 'throughput_kwh': t, 'reduction_pct': r} for t, r, c in sorted(v)]
                          for f, v in curves.items()},
               'b1_default': {'throughput_kwh': b1[0], 'reduction_pct': b1[1]},
               'u_frontier_at_b1_throughput_pct': u_at_b1,
               'matched_u_vs_b1': matched, 'seconds': time.time() - started}
    (args.out / 'frontier.json').write_text(json.dumps(summary, indent=1) + '\n', encoding='utf-8')
    print(f"episodes {len(common)}  seconds {summary['seconds']:.0f}")
    for f, v in curves.items():
        print(f'\n{f}')
        for t, r, c in sorted(v):
            print(f'  {c:14s} throughput {t:6.0f} kWh  reduction {r:5.2f}%')
    print(f"\nbeta=1 default: {b1[1]:.2f}% at {b1[0]:.0f} kWh; U frontier at that throughput: "
          f"{'outside range' if u_at_b1 is None else f'{u_at_b1:.2f}%'}")
    m = matched
    print(f"matched: b1 default minus U {m['u_setting']} ({m['u_throughput_kwh']:.0f} kWh): exceedance "
          f"{m['exceedance']['mean']:+.1f} kW [{m['exceedance']['ci95'][0]:+.1f},{m['exceedance']['ci95'][1]:+.1f}], "
          f"throughput {m['throughput']['mean']:+.1f} kWh [{m['throughput']['ci95'][0]:+.1f},{m['throughput']['ci95'][1]:+.1f}]")


if __name__ == '__main__':
    main()
