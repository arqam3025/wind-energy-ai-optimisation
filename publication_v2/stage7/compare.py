"""Stage 7 (EXPLORATORY) closed-loop comparison: each event-weighted forecaster versus upstream (beta = 0).

Usage:  python -m publication_v2.stage7.compare --out <run dir> [--stride 1]
Estimates with week-block bootstrap CIs; the one-sided Wilcoxon p-values are descriptive only.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from publication_v2.stage4.analysis import EXC, THR, descriptive, index
from publication_v2.stage6 import experiment as s6
from publication_v2.stage6.compare import cross

CONTROLLERS = ('uncontrolled', 'stochastic_skill', 'graded_mpc', 'lowpass_fast')
REFERENCE = 'upstream'


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--stride', type=int, default=1)
    args = parser.parse_args(argv)
    forecasts = tuple(s6.load_series(args.out))
    record = s6.run(args.out, controllers=CONTROLLERS, forecasts=forecasts, stride=args.stride)
    rows, table = descriptive(record['results']), index(record['results'])
    others = [f for f in forecasts if f not in (REFERENCE, 'persistence', 'perfect')]
    pairs = {f: {c: {'exceedance': cross(table, EXC, c, f, REFERENCE), 'throughput': cross(table, THR, c, f, REFERENCE)}
                 for c in CONTROLLERS if c != 'uncontrolled'} for f in others}
    (args.out / 'compare.json').write_text(json.dumps({'status': 'EXPLORATORY', 'episodes': record['episodes'],
                                                      'descriptive': rows, f'paired_vs_{REFERENCE}': pairs},
                                                     indent=1) + '\n', encoding='utf-8')
    print(f"episodes {record['episodes']}  seconds {record['seconds']:.0f}")
    for r in rows:
        if r['controller'] != 'uncontrolled':
            lo, hi = r['change_ci95_pct']
            print(f"{r['forecast']:15s} {r['controller']:17s} {r['change_vs_uncontrolled_pct']:+6.2f}% "
                  f'[{lo:+.2f},{hi:+.2f}]  thr {r["throughput_kwh"]:6.0f}')
    for f, by in pairs.items():
        print(f'\npaired {f} - {REFERENCE}')
        for c, d in by.items():
            e, t = d['exceedance'], d['throughput']
            print(f"  {c:17s} exceedance {e['mean']:+7.1f} kW [{e['ci95'][0]:+.1f},{e['ci95'][1]:+.1f}]"
                  f"  throughput {t['mean']:+6.1f} kWh [{t['ci95'][0]:+.1f},{t['ci95'][1]:+.1f}]")


if __name__ == '__main__':
    main()
