"""Stage 6 development comparison: closed loop for selected controllers, then paired upstream vs spatial.

Usage:  python -m publication_v2.stage6.compare --out <run dir> [--stride 2]
The run directory must already hold ``series.npz`` from ``experiment.prepare``.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.stats import wilcoxon

from publication_v2.stage4.analysis import EXC, THR, block_ci, descriptive, index, weekly

from . import experiment

CONTROLLERS = ('uncontrolled', 'adaptive', 'stochastic_skill', 'graded_mpc', 'lowpass_fast', 'graded_lowpass')
FORECASTS = ('persistence', 'lightgbm_spatial', 'upstream', 'perfect')


def cross(table, metric, controller, a, b):
    """Paired difference (forecast a - forecast b) for one controller on the shared episodes."""
    left, right = table[(a, controller)], table[(b, controller)]
    keys = sorted(set(left) & set(right))
    diff = np.array([left[k]['metrics'][metric] - right[k]['metrics'][metric] for k in keys])
    weeks = np.array([str(np.datetime64(k[:10], 'W')) for k in keys])
    means, _, _ = weekly(diff, weeks)
    lo, hi = block_ci(diff, weeks)
    p = float(wilcoxon(means, alternative='less', zero_method='zsplit').pvalue)
    return {'mean': float(diff.mean()), 'ci95': [lo, hi], 'weeks': int(len(means)), 'p_one_sided': p}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--stride', type=int, default=2)
    args = parser.parse_args(argv)
    record = experiment.run(args.out, controllers=CONTROLLERS, forecasts=FORECASTS, stride=args.stride)
    rows = descriptive(record['results'])
    table = index(record['results'])
    pairs = {c: {'exceedance': cross(table, EXC, c, 'upstream', 'lightgbm_spatial'),
                 'throughput': cross(table, THR, c, 'upstream', 'lightgbm_spatial')}
             for c in CONTROLLERS if c != 'uncontrolled'}
    (args.out / 'compare.json').write_text(json.dumps({'descriptive': rows, 'paired_upstream_vs_spatial': pairs},
                                                      indent=1) + '\n', encoding='utf-8')
    print(f"episodes {record['episodes']}  seconds {record['seconds']:.0f}")
    for r in rows:
        if r['controller'] != 'uncontrolled':
            lo, hi = r['change_ci95_pct']
            print(f"{r['forecast']:17s} {r['controller']:17s} {r['change_vs_uncontrolled_pct']:+6.2f}% "
                  f'[{lo:+.2f},{hi:+.2f}]  thr {r["throughput_kwh"]:6.0f}')
    print('\npaired upstream - lightgbm_spatial')
    for c, d in pairs.items():
        e, t = d['exceedance'], d['throughput']
        print(f"{c:17s} exceedance {e['mean']:+7.1f} kW [{e['ci95'][0]:+.1f},{e['ci95'][1]:+.1f}] p={e['p_one_sided']:.1e}"
              f"  throughput {t['mean']:+6.1f} kWh")


if __name__ == '__main__':
    main()
