"""How long a change takes from the command to its finished picture, in a scratch desktop without a window. Timings 3, 5, 6 and 10.
  python waits.py --check [arm...]     each arm shows that it does what it says; no time is taken or shown
The timing itself is started by timings.py alone.
One sample: the desktop is at rest (under a tenth of one processor for a second). START: just before the change is sent. The change is sent,
then a preview of the finished photograph is asked for, 1024 px, developed from the full-size master. STOP: its picture has arrived. Any work
that the desktop does by itself after the change (its own overview) runs inside the same time. Asking costs two round trips of the
control client, the same for every arm; `floor` is one of them, on a desktop at rest.
The desktop draws nothing here: the time until the tiles are on the screen is timing 2's (smooth.py)."""
import base64, sys
import common
from common import *
from gate import Peak, at_rest, cpu, median
B = G / 'waits'
e, a = (json.load(open(S / f'rec/new/dfly-black.strehl-{k}.json')) for k in ('edits', 'key-areas'))      # one Keep area over the wings, one Black
w = json.loads((LIB / RUN['weevil'] / 'result.strehl-edits.json').read_text(encoding='utf-8')); w['regions'] = e['regions']
class Client:
    """The desktop's own one-shot client, started without the Python helper in between."""
    def __init__(self, d): self.d, self.at = d, json.loads(d.session.read_text(encoding='utf-8'))['session']
    def send(self, command=None, rev=None):
        body = b'' if command is None else json.dumps({'expected_revision': rev, 'command': command}).encode()
        r = subprocess.run([str(self.d.exe), '--control', '--session', self.at, *(['--request', '-'] if body else [])], input=body, capture_output=True, env=ENV,
                           timeout=300, creationflags=0x08000000 | common.PRIORITY)
        o = json.loads(r.stdout) if r.stdout else {'error': r.stderr.decode(errors='replace')[-300:]}
        return o
    def snap(self): o = self.send(); return o['data']['revision'], o['data']['result']
def image_of(x):
    if isinstance(x, dict):
        if 'mime_type' in x and 'data' in x: return x['data']
        x = list(x.values())
    return next((r for r in map(image_of, x) if r), None) if isinstance(x, list) else None
PREVIEW = {'operation': 'preview', 'target': {'kind': 'final'}, 'max_side': 1024}
def picture(c, rev):
    """The finished picture's hash. A revision that moved on (the desktop saved something) is read again; the sample says so."""
    for again in range(40):
        o = c.send(PREVIEW, rev)
        if image_of(o): return hashlib.sha256(base64.b64decode(image_of(o))).hexdigest()[:12], again
        if 'evision' not in str(o.get('error')): raise RuntimeError('no preview: ' + str(o)[:400])
        rev, _ = c.snap()
    raise RuntimeError('the revision never stood still')
def sample(d, c, change, until=None):
    at_rest(d.pid); rev, s = c.snap(); built = s.get('relief_maps_built'); at_rest(d.pid)
    with Peak(d.pid) as m:
        c0, t0 = cpu(d.pid), time.perf_counter()                                   # START
        o = c.send(change, rev)
        if o.get('error'): raise RuntimeError(str(o)[:400])
        accepted = cpu(d.pid)
        if until:
            while True:
                rev, s = c.snap()
                if until(s): break
        else: rev = o['data'].get('revision', rev) if isinstance(o.get('data'), dict) else rev
        what, again = picture(c, rev)
        t, c1 = time.perf_counter() - t0, cpu(d.pid)                               # STOP
    _, s = c.snap(); then = s.get('relief_maps_built'); at_rest(d.pid); c2 = cpu(d.pid); _, s = c.snap(); last = s.get('relief_maps_built')
    work = max(c2 - c0, 1e-9)
    return dict(seconds=t, private=m.private, working=m.working, before=m.before, picture=what, again=again, maps=None if built is None else then - built,
                maps_after=None if built is None else last - then, inside=(c1 - c0) / work, unasked=(accepted - c0) / work, act=s.get('key_areas', {}).get('act'), readings=m.n)
def relief(v): return {'operation': 'set_relief', 'strength': round(v, 3)}
def choice(n): return {'operation': 'set_key_area', 'region_id': 'region-1', 'choice': n}
def exposure(v, dev): return {'operation': 'set_adjustments', 'adjustments': dict(dev['global'], exposure=v)}
# arm: (timing, program, key areas, Relief at the start, second photograph, what one sample changes, the maps it must build: None where the program does not say)
ARMS = {
 'edit-today':     (3, 'TODAY', None, 1.0, False, 'exposure', None), 'edit-off':     (3, 'NEW', None, 1.0, False, 'exposure', 0),
 'edit-keep':      (3, 'NEW', a, 1.0, False, 'exposure', 0),         'switch':       (3, 'NEW', a, 1.0, False, 'choice', 0),
 'relief-on-today': (5, 'TODAY', None, 0.0, False, 'on', None),      'relief-on-off': (5, 'NEW', None, 0.0, False, 'on', 2),
 'first-keep':     (5, 'NEW', None, 1.0, False, 'first', 2),
 'strength-today': (6, 'TODAY', None, 1.0, False, 'strength', None), 'strength-off': (6, 'NEW', None, 1.0, False, 'strength', 2),
 'strength-keep':  (6, 'NEW', a, 1.0, False, 'strength', 4),
 'photos-today':   (10, 'TODAY', None, 1.0, True, 'photo', None),    'photos-off':   (10, 'NEW', None, 1.0, True, 'photo', 2),
 'photos-keep':    (10, 'NEW', a, 1.0, True, 'photo', 4)}      # every load of a photograph is a new one to Relief: its maps are built again at each switch, with Keep or without
def session(arm, n, warm):
    """One program from its start to its end: `warm` samples that are not counted, then n."""
    timing, exe, areas, r0, two, kind, _ = ARMS[arm]; copies = B / arm; shutil.rmtree(copies, ignore_errors=True); rows = []
    copy_run(copies, 'dragonfly', e, areas, r0)
    if two: copy_run(copies, 'weevil', w, areas, r0)
    with Desk('waits-' + arm, {'TODAY': TODAY, 'NEW': NEW}[exe], copies, B / 'exports') as d:
        s = d.open('dragonfly'); c = Client(d); at_rest(d.pid); picture(c, c.snap()[0])      # the full-size picture and its map are there before the first sample
        if two:
            ids = {p: stack_of(d.catalog, p) for p in ('weevil', 'dragonfly')}
        import psutil; prio = psutil.Process(d.pid).nice()
        for i in range(warm + n):
            until = None
            if kind == 'exposure': step = ('low', 'high')[i % 2]; change = exposure(dict(low=.2, high=.4)[step], s['development'])
            elif kind == 'choice': step = ('key', 'keep', 'black')[i % 3]; change = choice(step)
            elif kind == 'on': step = 'on'; change = relief(1.0)
            elif kind == 'first': step = 'keep'; change = choice('keep')
            elif kind == 'strength': step = '%.2f' % (.95 - .01 * i); change = relief(float(step))      # never one that is still remembered
            else:
                step = ('weevil', 'dragonfly')[i % 2]; change = {'operation': 'select_stack', 'id': ids[step]}
                until = lambda s, want=ids[step]: s.get('active_stack') == want and s.get('photo_ready')
            rows.append(dict(sample(d, c, change, until), arm=arm, step=step, counted=i >= warm, normal_priority=prio == 32))
        at_rest(d.pid); f = []
        for _ in range(9): t = time.perf_counter(); c.snap(); f.append(time.perf_counter() - t)
        for q in rows: q['floor'] = median(f)
    shutil.rmtree(copies, ignore_errors=True)
    return rows
def plan(timing):
    """The sessions of one timing in their order, arms taken back and forth: (arm, samples, warm-up samples)."""
    arms = [k for k, v in ARMS.items() if v[0] == timing]; turn = lambda k: arms if k % 2 == 0 else arms[::-1]
    if timing == 5: return [(k, 1, 0) for i in range(5) for k in turn(i)]                          # the first time happens once in a program's life
    return [(k, *{3: (6, 3) if k == 'switch' else (6, 2), 6: (5, 1), 10: (6, 2)}[timing]) for i in range(2) for k in turn(i)]
def check(arms):
    good, pictures = True, {}
    for arm in arms:
        kind, want = ARMS[arm][5:]; rows = session(arm, dict(exposure=4, choice=6, on=1, first=1, strength=2, photo=4)[kind], dict(choice=3, photo=2, exposure=2).get(kind, 0))
        q = [r for r in rows if r['counted']]; P = {}
        for r in q: P.setdefault(r['step'], set()).add(r['picture'])
        pictures[arm] = {k: sorted(v) for k, v in P.items()}
        ok = [('each step gives one picture and no two the same', all(len(v) == 1 for v in P.values()) and len(set.union(*P.values())) == len(P)),
              ('maps built in the time: %s, wanted %s' % (sorted({str(r['maps']) for r in q}), want), all(r['maps'] == want for r in q)),
              ('none built after it', all(not r['maps_after'] for r in q)),
              ('work inside the time: %.0f %% or more' % (100 * min(r['inside'] for r in q)), min(r['inside'] for r in q) > .9),
              ('no picture had to be asked for again' if not any(r['again'] for r in q) else 'pictures asked for again: %d of %d' % (sum(r['again'] > 0 for r in q), len(q)), True),
              ('memory read %d times or more, most private at or over the start' % min(r['readings'] for r in q), min(r['readings'] for r in q) > 5 and all(r['private'] >= r['before'] for r in q))]
        if ARMS[arm][2] or arm == 'first-keep': ok.append(('the areas are in effect', all(r['act'] for r in q if r['step'] != 'key')))
        say(arm, '|', ' | '.join('%s: %s' % x for x in ok), '| work done before the change was even accepted: %.0f to %.0f %%' % (100 * min(r['unasked'] for r in q), 100 * max(r['unasked'] for r in q)))
        good = good and all(x for _, x in ok)
    for x, y in (('edit-today', 'edit-off'), ('relief-on-today', 'relief-on-off'), ('strength-today', 'strength-off'), ('photos-today', 'photos-off')):
        if x in pictures and y in pictures: same = pictures[x] == pictures[y]; say(x, 'and', y, 'give the same pictures:', same); good = good and same
    for x, y in (('edit-keep', 'edit-off'), ('strength-keep', 'strength-off'), ('photos-keep', 'photos-off')):
        if x in pictures and y in pictures: apart = not set(sum(pictures[x].values(), [])) & set(sum(pictures[y].values(), [])); say(x, 'and', y, 'give other pictures:', apart); good = good and apart
    return good
if __name__ == '__main__':
    if sys.argv[1:2] != ['--check']: raise SystemExit(__doc__)
    with held('waits check', 14.0): fine = check(sys.argv[2:] or list(ARMS))
    say('waits.py: every arm does what it says:', fine); raise SystemExit(0 if fine else 1)
