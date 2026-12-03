"""Stage 6 frozen-protocol runner for the SEALED third-site test (Hill of Towie 2025, turbine T10).

The 2024 validation check runs before the freeze through ``experiment.py --stage validation``.
This runner refuses unless:
- the protocol file's SHA-256 equals ``PROTOCOL_SHA256``;
- the git tree is clean;
- no completed run already exists in the output directory.

It records the commit, environment and SHA-256 of every output. It is run once; a resume is
allowed only from the same commit and protocol, and must be reported as a deviation.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROTOCOL = ROOT / 'docs' / 'STAGE6_CONFIRMATORY_PROTOCOL.md'
PROTOCOL_SHA256 = '079185f19f04d808d620ac871bd4a4cc29d13f41445194ef1e8a50fc9580365f'  # frozen 2026-12-03
FORECASTS = ('persistence', 'lightgbm', 'lightgbm_spatial', 'upstream', 'perfect')


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _git(*args) -> str:
    return subprocess.run(['git', *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()


def preflight(out: Path) -> dict:
    if PROTOCOL_SHA256 is None:
        raise SystemExit('Protocol not frozen: PROTOCOL_SHA256 is unset')
    if _sha(PROTOCOL) != PROTOCOL_SHA256:
        raise SystemExit('Protocol file does not match the frozen SHA-256')
    if _git('status', '--porcelain', '--untracked-files=no'):
        raise SystemExit('Tracked files are modified; run from a clean checkout of the frozen commit')
    if (out / 'COMPLETED.json').exists():
        raise SystemExit(f'{out} already holds a completed run; it is never overwritten')
    head = _git('rev-parse', 'HEAD')
    started = out / 'STARTED.json'
    if started.exists():
        previous = json.loads(started.read_text(encoding='utf-8'))
        if previous['git_head'] != head or previous['protocol_sha256'] != PROTOCOL_SHA256:
            raise SystemExit('A resume must use the same commit and protocol')
    import lightgbm
    import numpy
    import pandas
    import scipy

    return {'stage': 'sealed', 'site': 'hill_of_towie', 'target': 'T10', 'protocol_sha256': PROTOCOL_SHA256,
            'git_head': head, 'started_utc': datetime.now(UTC).isoformat(),
            'environment': {'python': platform.python_version(), 'numpy': numpy.__version__,
                            'pandas': pandas.__version__, 'scipy': scipy.__version__,
                            'lightgbm': lightgbm.__version__, 'platform': platform.platform()}}


def run(out: Path, workers: int):
    from publication_v2.stage4.analysis import descriptive, forecast_skill, render_skill

    from . import analysis, experiment

    record = preflight(out)
    out.mkdir(parents=True, exist_ok=True)
    if not (out / 'STARTED.json').exists():
        (out / 'STARTED.json').write_bytes((json.dumps(record, indent=1) + chr(10)).encode())
    if not (out / 'series.npz').exists():
        experiment.prepare(out, 'sealed', sealed_opt_in=True)
    results = experiment.run(out, forecasts=FORECASTS, workers=workers)
    tests, rows = analysis.primary_tests(results['results']), descriptive(results['results'])
    skill = forecast_skill(out)
    (out / 'tests.json').write_bytes((json.dumps({'tests': tests, 'descriptive': rows}, indent=1) + chr(10)).encode())
    (out / 'forecast_skill.json').write_bytes((json.dumps(skill, indent=1) + chr(10)).encode())
    text = analysis.render(tests, rows, results, 'Stage 6 sealed third-site test: Hill of Towie 2025 (T10)')
    (out / 'REPORT.md').write_bytes((text + render_skill(skill)).encode())
    files = sorted(p.name for p in out.iterdir() if p.is_file() and p.name != 'COMPLETED.json')
    completed = {**record, 'completed_utc': datetime.now(UTC).isoformat(),
                 'file_sha256': {name: _sha(out / name) for name in files}}
    (out / 'COMPLETED.json').write_bytes((json.dumps(completed, indent=1) + chr(10)).encode())
    print(text)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--workers', type=int, default=max(1, (os.cpu_count() or 2) - 1))
    args = parser.parse_args(argv)
    run(args.out, args.workers)


if __name__ == '__main__':
    sys.exit(main())
