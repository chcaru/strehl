"""Folds of my copies of the kept windows by the engine, one job at a time under the PC's lock.
    BENCH_HOME=<my folder> BENCH_LANE=qf-pitfit python -B folds.py <program>:<arm>:<window>[:<on>] ...
program: a file bin/strehl-<program>.exe of mine, or `main`, the program of main (read only). on: card, processor, both (as each arm has it below).
Out: folds/<program>-<window>-<arm>/ and a line each: exit, values that differ between card and processor, SHA-256 of the lights."""
import hashlib
import json
import os
import pathlib
import shutil
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / 'scripts'))
from bench import render                                                         # noqa: E402

G = pathlib.Path('G:/strehl-work/qf-pitfit')
MAIN = 'G:/strehl-work/tb-build-p1/bin/strehl-merged.exe'
HAZE, PITS = 'STREHL_PYRAMID_COARSE_EVIDENCE=', 'STREHL_PYRAMID_PITS='
FLOOR = [HAZE + 'relative-contrast']
ARMS = dict(off=([], 'both'), relative=([HAZE + 'relative'], 'both'), today=(FLOOR, 'both'), pits=([*FLOOR, PITS + 'two-reads'], 'processor'),
            pitsoff=([*FLOOR, PITS + 'off'], 'both'))
ARMS['pits64'] = (ARMS['pits'][0], 'processor', '--pits-check', 'sums-64')
ARMS['placebo'] = (ARMS['pits'][0], 'processor', '--pits-check', 'placebo')
ARMS['noise'] = (ARMS['pits'][0], 'processor', '--pits-check', 'engine-noise')
ARMS['hand'] = (ARMS['pits'][0], 'processor', '--pits-check', 'hand-noise')
ARMS['neutral'] = (ARMS['pits'][0], 'processor', '--pits-check', 'neutral')
ARMS['once'] = (ARMS['pits'][0], 'processor', '--pits-check', 'once')
# From round 4 on the form asks the camera's noise, which these windows' lists do not hold: whose it is. Programs before that do not know the word.
CAMERA, OLDER = ['--camera', 'ILCE-7CR:100'], ('main', 'p1', 'p2', 'p3', 's1', 'c1', 's2')
ENV = {'LOCALAPPDATA': str(G / 'local'), 'TEMP': str(G / 'tmp'), 'TMP': str(G / 'tmp'), 'STREHL_CACHE_DIR': str(G / 'cache'), 'STREHL_DECODE_THREADS': '4',
       'STREHL_READ_AHEAD_MB': '2048', 'STREHL_PYRAMID_WORKERS': '2'}


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()[:16] if p.exists() else None


for job in sys.argv[1:]:
    who, arm, w, *on = job.split(':')
    program = MAIN if who == 'main' else str(G / 'bin' / ('strehl-%s.exe' % who))
    sets, usual, *more = ARMS[arm]
    at, d = G / 'judge/store' / w, G / 'folds' / ('%s-%s-%s' % (who, w, arm))
    shutil.rmtree(d, ignore_errors=True)
    line = [program, 'window', str(at), '--on', on[0] if on else usual, '--out', str(d), '--filled-by', json.load(open(at / 'window.json'))['build'],
            *[q for s in sets for q in ('--set', s)], *more, *(CAMERA if PITS + 'two-reads' in sets and arm != 'hand' and who not in OLDER else [])]
    seen = render.run(d.name, render.START_GB, line, env=ENV)
    a = json.load(open(d / 'fold.json')) if (d / 'fold.json').exists() else {}
    print(d.name, sha(pathlib.Path(program)), 'exit', seen['exit'], 'differ', (a.get('differ') or {}).get('values'), 'card', sha(d / 'light-card.f32'), 'processor',
          sha(d / 'light-processor.f32'), a.get('processor', {}).get('pits', ''), 'peak GB', seen['peak_private_gb'], 'load %d %%' % seen['host_load_percent'], flush=True)
