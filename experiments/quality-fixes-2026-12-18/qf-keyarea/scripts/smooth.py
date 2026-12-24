"""Smoothness of moving the view over areas, and the time from letting go of a drawn or moved region to its finished picture. Offscreen,
one input script per arm, a fresh copy of the dragonfly each time, the owner's dark key, Relief 1.
  python smooth.py --check [arm...]     each arm once: what moved and what was drawn, read from the edits it saved and its end picture; no time is shown
  python smooth.py ON-THE-ROOTS-WORD    the timing: a warming round, then ABBA ABBA, on an idle PC, holding the lock
What each arm exercises:
 VIEW: twelve wheel steps in and six out, a rest, then the zoomed photograph dragged round a loop. The desktop fetches the tiles round the view
 beforehand, so the wheel is where tiles are awaited and the drag moves over ready ones. Every frame counts (check-smoothness.py compare).
  today   candidate 26, Develop as it opens, no areas              off     this build, the same                     (off against today)
  keep    this build, the same, two Keep areas and a Black one                                                      (keep against off)
  row     as keep, with the Backdrop tool out and a region selected, so the panel draws the row
  marks   as row, with Clipping on: its marks are drawn too, their pictures built on a worker                       (marks against row)
 LET GO: the button goes down, a path is drawn, the button goes up. While it is down only an outline moves: the picture is NOT developed
 then, so those frames say nothing about the areas and are not read. The figure is from the release to the frame in which the photograph is
 finished and stays so: developed with the new region, every tile of the view there and faded in (the trace's photo_settled). The
 photograph is as it opens, not zoomed.
  corner-key    a corner of the selected region goes from the photograph's left side to its right side; the region has no choice
  corner-keep   the same with Keep: Relief's second field is there already, the areas' shares are not      (corner-keep against corner-key)
  lasso         a loop is drawn with the lasso: a new region without a choice beside two Keep areas and a Black one"""
import json, os, shutil, sys, time, types, importlib.util, subprocess
CHECK = sys.argv[1:2] == ['--check']
if not CHECK and sys.argv[1:] != ['ON-THE-ROOTS-WORD']: raise SystemExit(__doc__)
from common import *
import psutil
import numpy as np
from PIL import Image
Z = G / ('smooth-check' if CHECK else 'smooth'); shutil.rmtree(Z, ignore_errors=True); Z.mkdir(parents=True)
sp = importlib.util.spec_from_file_location('smoothness', WT / 'scripts/check-smoothness.py'); H = importlib.util.module_from_spec(sp); sp.loader.exec_module(H)
def script(name, *phases):
    p = Z / (name + '.json'); p.write_text(json.dumps({'schema': 1, 'settle_ms': 6000 if name != 'view' else 1500, 'phases': list(phases)})); return p
LOOP = {'name': 'pan', 'kind': 'pan', 'target': 'photo', 'radius': .2, 'steps': 240, 'interval_ms': 8}
VIEW = script('view', {'name': 'zoom', 'kind': 'zoom', 'target': 'photo', 'steps': 18, 'out_steps': 6, 'interval_ms': 40}, LOOP)      # out_steps are among the steps: equal halves would end at the opening fit, where a drag moves nothing
# "scrub" with a press, on the photograph: down at 2 % of its width, straight across, up at 98 %. Steps of under 3 px: the desktop looks for
# a corner within 7 px of where the pointer is at the end of the frame that brings the press, and with longer steps it is past it by then.
# The pointer hovers there first: the script's first events wait for a frame and would come together with the press.
DRAG = script('drag', {'name': 'hover', 'kind': 'scrub', 'target': 'photo', 'passes': 2, 'steps': 60}, {'name': 'drag', 'kind': 'scrub', 'target': 'photo', 'press': True, 'passes': 1, 'steps': 480, 'interval_ms': 8})
DRAW = script('draw', dict(LOOP, name='draw'))
e, a = (json.load(open(S / f'rec/new/dfly-black.strehl-{k}.json')) for k in ('edits', 'key-areas'))
# The view arms' own regions, none of them under the photograph's centre: a press on a region drags that region and not the view.
BOX = [[[.25, .12], [.95, .12], [.95, .4], [.25, .4]], [[.25, .6], [.95, .6], [.95, .9], [.25, .9]], [[.03, .55], [.2, .55], [.2, .95], [.03, .95]]]
e['regions'] = [dict(e['regions'][0], id='region-%d' % (i + 1), name=n, shape=dict(kind='polygon', points=p)) for i, (n, p) in enumerate(zip(('Left wing', 'Right wing', 'Ground'), BOX))]
a = dict(format=1, areas=[dict(region='region-%d' % (i + 1), choice=c) for i, c in enumerate(('keep', 'keep', 'black'))])
CORNER = [[.02, .5], [.5, .2], [.6, .5], [.5, .8]]
ec = json.loads(json.dumps(e)); ec['regions'] = [dict(ec['regions'][0], shape=dict(kind='polygon', points=CORNER))]
ac = dict(format=1, areas=[dict(region=ec['regions'][0]['id'], choice='keep')])
ARMS = {'today': (TODAY, e, None, None, VIEW), 'off': (NEW, e, None, None, VIEW), 'keep': (NEW, e, a, None, VIEW),
        'row': (NEW, e, a, 'develop-key-area', VIEW), 'marks': (NEW, e, a, 'develop-key-marks', VIEW),
        'corner-key': (NEW, ec, None, 'develop-key-area', DRAG), 'corner-keep': (NEW, ec, ac, 'develop-key-area', DRAG), 'lasso': (NEW, e, a, 'develop-lasso', DRAW)}
if CHECK and sys.argv[2:]: ARMS = {k: ARMS[k] for k in sys.argv[2:]}
runs = {k: copy_run(Z / 'src' / k, 'dragonfly', v[1], v[2], 1.0) for k, v in ARMS.items()}
cats = {k: catalog(Z / ('cat-' + k), Z / 'src' / k, Z / 'exports') for k in ARMS}
real = subprocess.run
def with_capture(cmd, *x, **k):      # the harness has no --capture-settings: give the desktop the dead end
    if isinstance(cmd, list) and 'screenshot' in cmd: cmd = cmd + ['--capture-settings', str(next(iter(cats.values())).parent / 'capture.json')]
    return real(cmd, *x, **k)
H.subprocess = types.SimpleNamespace(**dict(vars(subprocess), run=with_capture))
for k in [k for k in os.environ if k.upper().startswith(('STREHL_', 'RAYON_'))]: del os.environ[k]
if CHECK: H.print_summary = lambda *_: None      # a check shows no time
H.print = lambda *_, **k: None if CHECK else print(*_, **k)
def let_go(out):
    """Ms from the release to the frame in which the photograph is finished and stays so, and what shows that it is."""
    t = json.loads((out / 'trace.json').read_text()); r = sorted((r for r in t['records'] if r['phase'] == len(t['phases']) - 1), key=lambda r: r['frame'])
    up = max(x['last_input_ms'] for x in r if x['events']); done = t['frame_out']
    down = [x for x in r if x['begin_ms'] < up]; after = [x for x in r if x['begin_ms'] >= up]
    busy = [i for i, x in enumerate(after) if not x['photo_settled']]          # frames in which the photograph was not finished
    end = after[busy[-1] + 1] if busy and busy[-1] + 1 < len(after) else None
    rest = bool(end) and after[-1]['begin_ms'] - end['begin_ms'] > 1000        # then finished for a second and more
    return sum(not x['photo_settled'] for x in down), len(busy), rest, (end[done] - up) if rest else None
def width_in_view(out):
    """How much of the photograph's width the end picture shows, read from the outlines of the two wings: they lie at 0.4 and 0.6 of its height."""
    p = np.asarray(Image.open(out / 'end.png').convert('RGB'), float)[130:976, 54:1200]      # the photograph's own part of the window
    rows = np.nonzero((np.median(p, 1).max(1) > 60) & (p.std(1).max(1) < 30))[0]; rows = [int(y) for k, y in enumerate(rows) if k == 0 or y - rows[k - 1] > 2]
    return .2 * 846 / (rows[1] - rows[0]) if len(rows) == 2 else None
def one(i, arm, tag):
    exe, edits, areas, over, how = ARMS[arm]; out = Z / ('%02d-%s%s' % (i, tag, arm)); load = psutil.cpu_percent(1.0)
    rc = H.main(['run', '--exe', str(exe), '--out', str(out), '--run', str(runs[arm]), '--catalog', str(cats[arm]), '--route', 'develop', '--script', str(how), *(['--overlay', over] if over else [])])
    plain = lambda regions: [(q['id'], q['name'], q['shape']['kind'], [[round(v, 5) for v in p] for p in q['shape'].get('points', [])]) for q in regions]
    after = plain(json.loads(next(out.glob('fixture/*.strehl-edits.json')).read_text())['regions']); was = plain(edits['regions'])
    kept = [r for r in after if r in was]; new = [r for r in after if r not in was]
    what = 'regions as they were: %d of %d' % (len(kept), len(was))
    if how == VIEW and arm == 'today':      # candidate 26 does not write the view into its trace
        seen = width_in_view(out); ok = after == was and seen is not None and seen < .5
        what += ' | at the end the view is %s of the width across, read from the regions in the end picture' % ('%.2f' % seen if seen else None)
    elif how == VIEW:
        t = json.loads((out / 'trace.json').read_text())['records']; v = [x['photo_view'] for x in t if x['phase'] == 1]; w = [q[2] - q[0] for q in v]
        reach = [max(q[k] for q in v) - min(q[k] for q in v) for k in (0, 1)]
        ok = after == was and max(w) < .5 and max(w) - min(w) < 1e-3 and min(reach) > .02
        what += ' | in the drag the view is %.2f of the width across (read from the end picture: %s) and its corner moves over %.2f by %.2f of the photograph' % (w[0], '%.2f' % (width_in_view(out) or 0), *reach)
        sharp = [x['photo_settled'] for x in t if x['phase'] == 1]; at_wheel = sum(not x['photo_settled'] for x in t if x['phase'] == 0); what += ' | tiles awaited: %s at the wheel, %s in the drag; sharp at the end: %s' % (*('yes' if n else 'no' for n in (at_wheel, sharp.count(False))), sharp[-1]); ok = ok and sharp[-1] and at_wheel > 0
    else:
        early, busy, rest, ms = let_go(out)
        what += ' | frames that develop while the button is down: %d, after it: %s, then finished and at rest: %s' % (early, 'some' if busy else 'none', rest)
        if how == DRAG:
            p = new[0][3] if new else []; ok = len(after) == 1 and p[1:] == CORNER[1:] and abs(p[0][0] - .98) < .01 and abs(p[0][1] - .5) < .01
            what += ' | the corner went from %s to %s, the other three stayed: %s' % (CORNER[0], [round(v, 3) for v in p[0]] if p else None, p[1:] == CORNER[1:])
        else: ok = len(kept) == len(was) and len(new) == 1; what += ' | a new region of %s points' % (len(new[0][3]) if new else None)
        ok = ok and not early and rest
        if not CHECK: say('let go', out.name, 'to the finished picture', '%.0f ms' % ms if rest else 'NOT FINISHED: the run does not count')
    say(out.name, 'exit', rc, what, '| does what it says:', ok, '' if CHECK else '| host load before %.0f %%' % load)
    return ok and rc == 0
with held('smooth check' if CHECK else "smoothness, on the root's word", 10.0):
    order = [('', a_) for a_ in ARMS] if CHECK else [('warm-', a_) for a_ in ARMS] + [('', a_) for r in (1, -1, 1, -1) for a_ in list(ARMS)[::r]]
    good = [one(i, arm, tag) for i, (tag, arm) in enumerate(order)]
if not all(good): raise SystemExit('an arm does not do what it says')
