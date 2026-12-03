"""Stage 6 analysis (third site): primary tests for the upstream-sensing forecaster and the graded switch.

Inference as in Stages 4–5: the unit is the ISO week (paired episode differences averaged within a
week), a one-sided Wilcoxon signed-rank test on the weekly means minus the margin, week-block
bootstrap 95% CIs (4,000 resamples, seed 20261117) and Holm correction across all primary tests.

Unlike Stage 5, a contrast may compare two forecasts under one controller. Each side of a test is
a (forecast, controller) pair, and the episodes are paired by start time.
"""

from __future__ import annotations

import numpy as np
from scipy.stats import wilcoxon

from publication_v2.stage4.analysis import EXC, THR, block_ci, holm, index, weekly

G, P, UP, SP = 'graded_mpc', 'stochastic_skill', 'upstream', 'lightgbm_spatial'
# (id, metric, left (forecast, controller), right (forecast, controller), margin spec or None, description)
# margin spec: ('U', f) -> f x mean uncontrolled exceedance with the upstream forecast;
#              ('T', f) -> f x mean throughput of the right-hand side.
TESTS = (
    ('U1', EXC, (UP, G), (SP, G), None, 'Upstream forecast lowers exceedance for G vs the Stage 4/5 forecast'),
    ('U2', EXC, (UP, 'lowpass_fast'), (SP, 'lowpass_fast'), None, 'Upstream forecast lowers exceedance for the low-pass filter'),
    ('U3', EXC, (UP, G), (UP, 'uncontrolled'), None, 'G with the upstream forecast reduces exceedance vs no battery'),
    ('U4', THR, (UP, G), (UP, P), None, 'G uses less throughput than the binary switch P (upstream forecast)'),
    ('U5', EXC, (UP, G), (UP, P), ('U', 0.01), 'G exceedance non-inferior to P (margin 1% of U; upstream forecast)'),
    ('U6', THR, (UP, G), (SP, G), ('T', 0.10), 'Upstream forecast adds no material battery use for G (margin 10%)'),
)


def _paired(table, metric, left, right):
    a, b = table[left], table[right]
    keys = sorted(set(a) & set(b))
    diff = np.array([a[k]['metrics'][metric] - b[k]['metrics'][metric] for k in keys])
    weeks = np.array([str(np.datetime64(k[:10], 'W')) for k in keys])
    return diff, weeks, keys


def primary_tests(results, tests=TESTS):
    table = index(results)
    u = float(np.mean([r['metrics'][EXC] for r in table[(UP, 'uncontrolled')].values()]))
    rows = []
    for tid, metric, left, right, spec, text in tests:
        diff, weeks, keys = _paired(table, metric, left, right)
        if spec is None:
            margin = 0.0
        elif spec[0] == 'U':
            margin = spec[1] * u
        else:
            margin = spec[1] * float(np.mean([table[right][k]['metrics'][metric] for k in keys]))
        means, _, _ = weekly(diff, weeks)
        p = float(wilcoxon(means - margin, alternative='less', zero_method='zsplit').pvalue)
        lo, hi = block_ci(diff, weeks)
        rows.append({'test': tid, 'metric': metric, 'left': list(left), 'right': list(right), 'description': text,
                     'episodes': int(len(diff)), 'weeks': int(len(means)), 'U_kw': u, 'margin': margin,
                     'mean_difference': float(diff.mean()), 'ci95_block_bootstrap': [lo, hi], 'p_one_sided': p})
    for row, adjusted in zip(rows, holm([r['p_one_sided'] for r in rows]), strict=True):
        row['p_holm'], row['supported'] = float(adjusted), bool(adjusted < 0.05)
    return rows


def render(tests, rows, record, title):
    lines = [f'# {title}', '', f"Episodes: {record['episodes']} (paired). Inference unit: ISO week; Wilcoxon on weekly "
             'means; CIs from a week-block bootstrap; Holm across all primary tests.', '', '## Primary tests', '',
             '| Test | Claim | Left − right | Margin | Mean diff [95% CI] | weeks | p (Holm) | Supported |',
             '|---|---|---|---|---|---|---|---|']
    for t in tests:
        lo, hi = t['ci95_block_bootstrap']
        lines.append(f"| {t['test']} | {t['description']} | {'/'.join(t['left'])} − {'/'.join(t['right'])} | "
                     f"{t['margin']:.1f} | {t['mean_difference']:+.1f} [{lo:+.1f}, {hi:+.1f}] | {t['weeks']} | "
                     f"{t['p_holm']:.2e} | {'yes' if t['supported'] else 'no'} |")
    lines += ['', '## All controllers', '', '| Forecast | Controller | Change vs none [95% CI] | Throughput kWh/ep | '
              'Idle (binary switch) | Safety viol. |', '|---|---|---|---|---|---|']
    for r in rows:
        if r['controller'] == 'uncontrolled':
            continue
        lo, hi = r['change_ci95_pct']
        lines.append(f"| {r['forecast']} | {r['controller']} | {r['change_vs_uncontrolled_pct']:+.2f}% "
                     f"[{lo:+.2f}, {hi:+.2f}] | {r['throughput_kwh']:.0f} | {r['skill_gated_fraction']:.2f} | "
                     f"{r['safety_violations']} |")
    return '\n'.join(lines) + '\n'
