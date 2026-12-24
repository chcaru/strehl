"""PREPARED, NOT RUN: smoothness of drawing a region and of moving the view over one that keeps the subject. It starts only as
`python smooth.py ON-THE-ROOTS-WORD`, on an idle PC, holding the lock. Alternating arms (ABBA), offscreen, one input script:
  today  candidate 24, Develop as it opens, the same edits (it has no areas)      zoom, pan
  off    this build, Backdrop out, the same edits without the areas' file          zoom, pan
  keep   this build, Backdrop out, two Keep areas over both wings and a Black one   zoom, pan
  marks  the same with Clipping on (its marks are built on a worker)               zoom, pan
  lasso  this build, the lasso out over the kept picture: the pan phase draws a loop   zoom, draw
  corner-key   this build, a selected region with one corner at the photograph's centre, no choice: the pan's press lands on the
               corner, so the pan phase drags it                                   zoom, drag
  corner-keep  the same with Keep, so every step moves what the key leaves            zoom, drag
check-smoothness.py compare gates: off against today, keep against off, marks against keep, corner-keep against corner-key (first look
that the corner moved: the run's own picture before and after). lasso has no arm in candidate 24
(that build cannot be opened with the lasso out offscreen); its numbers are read as they are.
Switching Key / Keep / Black: toggle.py times it through the agent's command, which is the row's own path."""
import json, os, shutil, sys, time, types, importlib.util, subprocess
if sys.argv[1:] != ['ON-THE-ROOTS-WORD']: raise SystemExit(__doc__)
from common import *
import psutil
Z = G / 'smooth'; shutil.rmtree(Z, ignore_errors=True); Z.mkdir(parents=True)
sp = importlib.util.spec_from_file_location('smoothness', WT / 'scripts/check-smoothness.py'); H = importlib.util.module_from_spec(sp); sp.loader.exec_module(H)
script = Z / 'script.json'; script.write_text(json.dumps({'schema': 1, 'settle_ms': 1500, 'phases': [
    {'name': 'zoom', 'kind': 'zoom', 'target': 'photo', 'steps': 24, 'out_steps': 12, 'interval_ms': 40},
    {'name': 'pan', 'kind': 'pan', 'target': 'photo', 'radius': .2, 'steps': 240, 'interval_ms': 8}]}))
e, a = (json.load(open(S / f'rec/new/dfly-black.strehl-{k}.json')) for k in ('edits', 'key-areas'))
ec = json.loads(json.dumps(e)); ec['regions'] = [dict(ec['regions'][0], shape=dict(kind='polygon', points=[[.5, .5], [.75, .4], [.8, .7], [.55, .75]]))]
ac = dict(format=1, areas=[dict(region=ec['regions'][0]['id'], choice='keep')])
EDITS = {'corner-key': ec, 'corner-keep': ec}
ARMS = {'today': (OLD, None, None), 'off': (NEW, None, 'develop-key-area'), 'keep': (NEW, a, 'develop-key-area'), 'marks': (NEW, a, 'develop-key-marks'), 'lasso': (NEW, a, 'develop-lasso'),
        'corner-key': (NEW, None, 'develop-key-area'), 'corner-keep': (NEW, ac, 'develop-key-area')}
runs = {k: copy_run(Z / 'src' / k, 'dragonfly', EDITS.get(k, e), v[1]) for k, v in ARMS.items()}
cats = {k: catalog(Z / ('cat-' + k), Z / 'src' / k, Z / 'exports') for k in ARMS}
real = subprocess.run
def with_capture(cmd, *x, **k):      # the harness has no --capture-settings: give the desktop the dead end
    if isinstance(cmd, list) and 'screenshot' in cmd: cmd = cmd + ['--capture-settings', str(Z / 'cat-keep' / 'capture.json')]
    return real(cmd, *x, **k)
H.subprocess = types.SimpleNamespace(**dict(vars(subprocess), run=with_capture))
for k in [k for k in os.environ if k.upper().startswith(('STREHL_', 'RAYON_'))]: del os.environ[k]
with held('smoothness, on the root\'s word', 10.0):
    for i, arm in enumerate(list(ARMS) + list(ARMS) + list(ARMS)[::-1] + list(ARMS) + list(ARMS)[::-1]):      # the first round warms the caches
        exe, _, over = ARMS[arm]; out = Z / ('%02d-%s%s' % (i, 'warm-' if i < len(ARMS) else '', arm)); load = psutil.cpu_percent(1.0)
        rc = H.main(['run', '--exe', str(exe), '--out', str(out), '--run', str(runs[arm]), '--catalog', str(cats[arm]), '--route', 'develop', '--script', str(script), *(['--overlay', over] if over else [])])
        say('smooth', out.name, 'exit', rc, 'host load before %.0f %%' % load)
