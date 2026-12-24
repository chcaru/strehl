"""Smoothness of moving the view over areas, and the time from letting go of a drawn or moved region to its finished picture. Offscreen,
one input script per arm, a fresh copy of the dragonfly each time, the owner's dark key, Relief 1.
  python smooth.py --check [arm...]     each arm once: what moved and what was drawn, read from the edits it saved and its end picture; no time is shown
The timing itself is started by timings.py alone: timings 1, 2 and 9.
What each arm exercises:
 VIEW: twelve wheel steps in and six out, a rest, then the zoomed photograph dragged round a loop. The desktop fetches the tiles round the view
 beforehand, so the wheel is where tiles are awaited and the drag moves over ready ones. Every frame counts (check-smoothness.py compare).
  today   candidate 26, Develop as it opens, no areas              off     this build, the same                     (off against today)
  keep    this build, the same, two Keep areas and a Black one                                                      (keep against off)
  row     as keep, with the Backdrop tool out and a region selected, so the panel draws the row
  marks   as row, with Clipping on: its marks are drawn over the photograph; they were built before the script starts (marks against row)
 LET GO: the button goes down, a path is drawn, the button goes up. While it is down only an outline moves: the picture is NOT developed
 then, so those frames say nothing about the areas and are not read. The figure is from the release to the frame in which the photograph is
 finished and stays so: developed with the new region, every tile of the view there and faded in (the trace's photo_settled). The
 photograph is as it opens, not zoomed.
  corner-key    a corner of the selected region goes from the photograph's left side to its right side; the region has no choice
  corner-keep   the same with Keep: Relief's second field is there already, the areas' shares are not      (corner-keep against corner-key)
  clip-none, clip-keep   the corner arms again with Clipping on. The figure is from the release to the frame that uploads the new marks: a
                picture of 1024 px developed for them on their worker and, with a Keep area, a second one   (clip-keep against clip-none)
  lasso         a loop is drawn with the lasso: a new region without a choice beside two Keep areas and a Black one"""
import json, os, shutil, sys, time, types, importlib.util, subprocess
CHECK = sys.argv[1:2] == ['--check']      # imported by timings.py this is False: then figures are taken
if __name__ == '__main__' and not CHECK: raise SystemExit(__doc__)
from common import *
from gate import Peak
import contextlib, threading
import psutil
import numpy as np
from PIL import Image
Z = G / ('smooth-check' if CHECK else 'smooth')
sp = importlib.util.spec_from_file_location('smoothness', WT / 'scripts/check-smoothness.py'); H = importlib.util.module_from_spec(sp); sp.loader.exec_module(H)
SCRIPTS = {}
def script(name, *phases):
    p = Z / (name + '.json'); SCRIPTS[p] = json.dumps({'schema': 1, 'settle_ms': 6000 if name != 'view' else 1500, 'phases': list(phases)}); return p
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
        'corner-key': (NEW, ec, None, 'develop-key-area', DRAG), 'corner-keep': (NEW, ec, ac, 'develop-key-area', DRAG), 'lasso': (NEW, e, a, 'develop-lasso', DRAW),
        'clip-none': (NEW, ec, None, 'develop-key-marks', DRAG), 'clip-keep': (NEW, ec, ac, 'develop-key-marks', DRAG)}
runs, cats = {}, {}
def prepare(arms):
    shutil.rmtree(Z, ignore_errors=True); Z.mkdir(parents=True); runs.clear(); cats.clear()
    for how in (VIEW, DRAG, DRAW): how.write_text(SCRIPTS[how], encoding='utf-8')
    for k in arms: runs[k] = copy_run(Z / 'src' / k, 'dragonfly', ARMS[k][1], ARMS[k][2], 1.0); cats[k] = catalog(Z / ('cat-' + k), Z / 'src' / k, Z / 'exports')
real = subprocess.run
def with_capture(cmd, *x, **k):      # the harness has no --capture-settings: give the desktop the dead end
    if isinstance(cmd, list) and 'screenshot' in cmd: cmd = cmd + ['--capture-settings', str(next(iter(cats.values())).parent / 'capture.json')]
    return real(cmd, *x, **k)
H.subprocess = types.SimpleNamespace(**dict(vars(subprocess), run=with_capture))
for k in [k for k in os.environ if k.upper().startswith(('STREHL_', 'RAYON_'))]: del os.environ[k]
if CHECK: H.print_summary = lambda *_: None      # a check shows no time
H.print = lambda *_, **k: None if CHECK else print(*_, **k)
MARKS, OVERVIEW = 1024 * 683 * 4, 1600 * 1067 * 4      # bytes of the marks' picture and of the photograph's overview, as the trace counts them
def marks_drawn(out):
    """Ms from the release to the frame that uploads the last marks' picture, and how many came: while the button is down, and after it."""
    t = json.loads((out / 'trace.json').read_text()); r = [x for x in t['records'] if x['phase'] == len(t['phases']) - 1]; up = max(x['last_input_ms'] for x in r if x['events'])
    has = lambda x: any(0 <= (x.get('texture_bytes') or 0) - n < 2e5 for n in (MARKS, MARKS + OVERVIEW)); got = [x for x in r if has(x)]
    late = [x for x in got if x['begin_ms'] >= up]; return len(got) - len(late), len(late), late[-1][t['frame_out']] - up if late else None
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
class Watch:
    """The peak memory of the desktop that the harness starts: found by its program and its start, then read every 50 ms."""
    def __init__(self, exe): self.exe, self.since, self.m, self.stop = pathlib.Path(exe), time.time(), None, threading.Event()
    def loop(self):
        while not self.stop.wait(.05):
            if self.m is None:
                for p in psutil.process_iter(['name', 'create_time']):
                    if p.info['name'] == self.exe.name and p.info['create_time'] >= self.since - 1:
                        with contextlib.suppress(psutil.Error): self.m = Peak(p.pid)
            else:
                with contextlib.suppress(psutil.Error): self.m.read()
    def __enter__(self): self.t = threading.Thread(target=self.loop, daemon=True); self.t.start(); return self
    def __exit__(self, *_): self.stop.set(); self.t.join()
def one(i, arm, tag=''):
    """One launch. In a check: whether the arm did what it says. In a timing: its rows."""
    exe, edits, areas, over, how = ARMS[arm]; out = Z / ('%02d-%s%s' % (i, tag, arm))
    with Watch(exe) as desk:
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
        if arm in ('row', 'marks'):
            black = float((np.asarray(Image.open(out / 'end.png').convert('RGB'))[130:976, 54:1200].max(2) == 0).mean()); ok = ok and (black > .2 if arm == 'row' else black < .1)      # the row arm has a third of the view pure black
            what += ' | pure black in view: %.0f %% (the marks paint over it)' % (100 * black)
    else:
        early, busy, rest, ms = let_go(out)
        what += ' | frames that develop while the button is down: %d, after it: %s, then finished and at rest: %s' % (early, 'some' if busy else 'none', rest)
        if how == DRAG:
            p = new[0][3] if new else []; ok = len(after) == 1 and p[1:] == CORNER[1:] and abs(p[0][0] - .98) < .01 and abs(p[0][1] - .5) < .01
            what += ' | the corner went from %s to %s, the other three stayed: %s' % (CORNER[0], [round(v, 3) for v in p[0]] if p else None, p[1:] == CORNER[1:])
        else: ok = len(kept) == len(was) and len(new) == 1; what += ' | a new region of %s points' % (len(new[0][3]) if new else None)
        ok = ok and not early and rest
        if arm.startswith('clip'):
            early_marks, late, ms = marks_drawn(out); ok = ok and early_marks == 0 and late == 1
            what += ' | pictures of marks uploaded while the button is down: %d, after it: %d' % (early_marks, late)
    memory = 0 if desk.m is None else max(desk.m.private, desk.m.system)      # the whole launch, the opening with it
    ok = ok and rc == 0 and memory > 6e8
    if CHECK: say(out.name, 'exit', rc, what, '| memory read %d times' % (desk.m.n if desk.m else 0), '| does what it says:', ok); return ok
    common_ = dict(arm=arm, private=memory, working=desk.m.working if desk.m else 0, before=0, picture='', counted=ok)      # an arm that did something else does not count
    if how != VIEW: return [dict(common_, step='from letting go to the ' + ('new marks' if arm.startswith('clip') else 'finished picture'), seconds=(ms or 0) / 1000)]
    phases = json.loads((out / 'result.json').read_text())['summary']['phases']
    return [dict(common_, step='%s %s %s' % (p['name'], m, q), seconds=p[m][q + '_ms'] / 1000) for p in phases for m in ('latency', 'frame_time', 'interval')
            for q, least in (('p95', 15), ('p99', 100)) if p[m]['n'] >= least]      # the wheel gives about 18 readings: its p95 is its largest
TIMING = {1: ['today', 'off', 'keep', 'row', 'marks'], 2: ['corner-key', 'corner-keep', 'lasso'], 9: ['clip-none', 'clip-keep']}
def plan(timing):
    """One launch of each arm that is not counted, then four of each, back and forth."""
    arms = TIMING[timing]; return [(k, False) for k in arms] + [(k, True) for i in range(4) for k in (arms if i % 2 == 0 else arms[::-1])]
if __name__ == '__main__':
    psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS); arms = sys.argv[2:] or list(ARMS)
    with held('smooth check', 10.0): prepare(arms); good = [one(i, k) for i, k in enumerate(arms)]
    say('smooth.py: every arm does what it says:', all(good)); raise SystemExit(0 if all(good) else 1)
