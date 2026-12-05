"""Stage 7 figure (EXPLORATORY, POST HOC): reduction-versus-throughput frontiers for the graded controller.

Reads only the tracked ``frontier.json`` summaries. One panel per period (2021 tuning, 2022-2023
check). Each line is the graded controller G swept over the saturation ``skill_full`` (left end:
least aggressive), with the Stage 6 upstream forecast U and with the event-weighted forecast
(beta = 1). The frozen default setting (0.30) is drawn larger.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402

from publication_v2.stage4.figures import INK, MUTED, SURFACE  # noqa: E402

BLUE, GRID = '#2a78d6', '#e6e6e3'
RESULTS = Path(__file__).resolve().parent / 'results'
PANELS = (('(a) 2021 (tuning year)', 'tune_2021/frontier.json'),
          ('(b) 2022–2023 (check years)', 'check_2022_2023/frontier.json'))
SERIES = (('upstream', 'U: Stage 6 upstream forecast', INK, 'o'),
          ('event_b1', 'β = 1: event-weighted forecast', BLUE, 'o'))
DEFAULT = 'graded_s0.30'


def figure(results: Path, out: Path):
    plt.rcParams.update({'font.size': 9, 'axes.edgecolor': MUTED, 'axes.labelcolor': INK, 'xtick.color': MUTED,
                         'ytick.color': MUTED, 'axes.spines.top': False, 'axes.spines.right': False,
                         'figure.facecolor': SURFACE, 'axes.facecolor': SURFACE})
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), sharey=False)
    for ax, (title, rel) in zip(axes, PANELS):
        curves = json.loads((results / rel).read_text(encoding='utf-8'))['curves']
        for key, label, colour, marker in SERIES:
            pts = sorted(curves[key], key=lambda p: p['throughput_kwh'])
            xs, ys = [p['throughput_kwh'] for p in pts], [p['reduction_pct'] for p in pts]
            ax.plot(xs, ys, color=colour, lw=2, zorder=2, label=label)
            ax.scatter(xs, ys, s=22, marker=marker, color=colour, edgecolors=SURFACE, lw=1, zorder=3)
            d = next(p for p in pts if p['setting'] == DEFAULT)
            ax.scatter(d['throughput_kwh'], d['reduction_pct'], s=90, marker='o', color=SURFACE, edgecolors=colour,
                       lw=2, zorder=4)
        ax.set_xlim(0, 400)
        ax.set_xlabel('Battery throughput (kWh per 8-h episode)')
        ax.set_ylabel('Exceedance reduction vs no battery (%)')
        ax.set_title(title, loc='left', fontsize=10, color=INK)
        ax.grid(color=GRID, lw=.6, zorder=0)
        ax.set_ylim(0, None)
    axes[0].legend(loc='lower right', frameon=False, fontsize=8)
    axes[1].text(.98, .03, 'Each line: G swept over the graded-weight saturation (left: least aggressive).'
                 + chr(10) + 'Open circle: frozen default (0.30). Exploratory, post hoc; development data only.',
                 transform=axes[1].transAxes, fontsize=7, color=MUTED, ha='right')
    fig.tight_layout()
    out.mkdir(parents=True, exist_ok=True)
    for ext in ('png', 'pdf'):
        fig.savefig(out / f'fig8_control_aware_frontier.{ext}', dpi=300, bbox_inches='tight')
    plt.close(fig)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--results', type=Path, default=RESULTS)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args(argv)
    figure(args.results, args.out)


if __name__ == '__main__':
    main()
