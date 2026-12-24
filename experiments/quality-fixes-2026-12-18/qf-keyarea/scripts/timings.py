"""All ten timings that rule 51 asks for before the key areas may be installed, in order, into one table.
  python timings.py --plan                 the ten as they were fixed beforehand; starts nothing
  python timings.py --check                the three scripts' own checks, the table and the gate on made-up samples; no time is taken or shown
  python timings.py ON-THE-ROOTS-WORD      the timings. Refused unless idle_s is 300 or more, wow is 0 and the quiet flag is up
The host's load is read before and after each timing. A timing during which somebody came to the PC or the flag went down is not counted,
and everything stops there: its line says INCOMPLETE and how many samples there are; nothing is filled in from another run (rule 54)."""
import collections, json, pathlib, subprocess, sys, time
sys.dont_write_bytecode = True
WORD = 'ON-THE-ROOTS-WORD'
D, J = 'the dragonfly (dark key, 9504 x 6336)', 'the Cyphogastra (seeded ground key, 9504 x 6336)'
CMD = 'a change is sent to a resting scratch desktop'; PIC = 'its finished picture (1024 px, from the full-size master) has arrived'
MEM = {'desktop': "the scratch desktop's private bytes every 10 ms within the sample, and what they rise over the sample's start", 'launch': "the desktop's highest private bytes of the whole launch (Windows' own peak, read every 50 ms)",
       'export': "the program's highest private bytes from its start to its end (Windows' own peak, read every 10 ms)"}
SAME = 'off over today by more than 5 % and 0.05 s, or more than 5 % and 0.1 GB'; FRAMES = 'a p95 or p99 over the arm before it by more than 10 % and 1 ms (as check-smoothness.py)'
# number: (what, photograph, build pair, start, stop, memory, what counts as a regression)
TEN = {
 1: ('Zoom and drag in Develop, Relief 1', D, 'candidate 26; this build without an areas file, with two Keep and a Black, with the row, with Clipping', 'each wheel step or pointer move is due', 'its frame is out', 'launch', FRAMES),
 2: ('From letting go to the finished photograph on the screen', D, 'this build, a moved corner without and with Keep; a lasso (candidate 26 does not trace it)', 'the button goes up', 'the photograph is developed and sharp and stays so', 'launch', 'Keep over no choice by more than 1.25 maps (timing 5)'),
 3: ('Key, Keep, Black, against an exposure change', D, 'candidate 26 and this build without an areas file; this build with areas', CMD, PIC, 'desktop', SAME + '; areas or a switch over off by more than 25 % and 0.1 s'),
 4: ('Relief 1 without an area: the export (the view is timing 3, today and off)', D + ' and ' + J, 'candidate 26; this build without an areas file', 'the command line starts', 'it has ended, the TIFF is written', 'export', SAME),
 5: ('The first Keep with Relief on: the second map', D, 'candidate 26 and this build turn Relief on (one pair of maps); this build chooses the first Keep (one pair)', CMD + ', once in its life', PIC, 'desktop', SAME + '; the first Keep over turning Relief on by more than 15 %, or 0.2 GB more rise'),
 6: ("Relief's strength changed while a Keep area is in effect", D, 'candidate 26 and this build without an areas file (one pair of maps each time); this build with Keep (two)', CMD + ', a strength never used before', PIC, 'desktop', SAME + '; Keep over off by more than 1.25 maps'),
 7: ('Full-size export, TIFF with Relief 0 and 1, HDR with Relief 1', D + ' and ' + J, 'candidate 26; this build without an areas file and with Keep', 'the command line starts', 'it has ended, the file is written', 'export', SAME + '; Keep over off by more than 10 % and 0.3 s, with Relief by 1.25 maps more, or by more than 1.4 GB'),
 8: ('The same with a lasso of 256 points and a brush stroke of 1024', D, 'this build: no area, the Keep of timing 7, the lasso, the stroke', 'the command line starts', 'it has ended, the file is written', 'export', 'lasso or stroke over Keep by more than 25 % and 0.5 s, or more than 0.2 GB'),
 9: ("Clipping's marks after a moved corner", D, 'this build, without and with Keep (the marks of candidate 26 need its window)', 'the button goes up', "the new marks' picture is on the screen", 'launch', 'Keep over no choice by more than 1.25 maps and 25 %'),
 10: ('Two photographs back and forth, Relief 1', D + ' and the weevil (dark key, the same size)', 'candidate 26 and this build without an areas file; this build with Keep on both', 'the other photograph is asked for, from a resting desktop', 'it is loaded and ' + PIC, 'desktop', SAME + '; Keep over off by more than 1.25 maps (maps are built again at each switch: one pair without Keep, two with it)')}
def samples(n, keep, still):
    """All samples of timing n, one after another, each handed to `keep` as soon as it is there."""
    import exports, smooth, waits
    if n in smooth.TIMING:
        smooth.prepare(smooth.TIMING[n])
        for i, (arm, counts) in enumerate(smooth.plan(n)):
            still()
            for r in smooth.one(i, arm, '' if counts else 'warm-'): keep(dict(r, counted=r['counted'] and counts))
    elif n in (4, 7, 8):
        for i, cell in enumerate([p for p in dict.fromkeys(exports.plan(n))][:1] + exports.plan(n)): still(); keep(dict(exports.one(*cell), counted=i > 0))      # the first cell once more in front: the disk's cache
    else:
        for arm, k, warm in waits.plan(n):
            still()
            for r in waits.session(arm, k, warm): keep(r)
def planned(n):
    """How many counted samples each arm should have."""
    import exports, smooth, waits
    c = collections.Counter()
    if n in smooth.TIMING:
        for arm, counts in smooth.plan(n): c[arm] += counts
    elif n in (4, 7, 8):
        for p, f, r, x in exports.plan(n): c['%s %s Relief %s, %s' % (p, f.upper(), r, x)] += 1
    else:
        for arm, k, _ in waits.plan(n): c[arm] += k
    return c
def median(v): v = sorted(v); m = len(v) // 2; return v[m] if len(v) % 2 else (v[m - 1] + v[m]) / 2
def cells(rows):
    """Arm (and step where steps differ in kind) to its median, spread, memory."""
    out = {}
    for r in rows:
        if r['counted']: k = r['arm'] if r['timing'] != 1 else r['arm'] + ', ' + r['step']; out.setdefault((r['timing'], k), []).append(r)
    return {k: dict(n=len(v), s=median([r['seconds'] for r in v]), low=min(r['seconds'] for r in v), high=max(r['seconds'] for r in v), private=max(r['private'] for r in v), rise=max(r['private'] - r['before'] for r in v) if v[0]['before'] else None,
                    working=max(r['working'] for r in v)) for k, v in out.items()}
def judge(C):
    """[(timing, words, True when it is a regression)] by the limits in TEN. A comparison whose arm is missing is said, never passed."""
    J_ = []
    def s(n, k): return C[(n, k)]['s']
    def add(n, words, arms, f):
        if any((n_, a) not in C for n_, a in arms): J_.append((n, words + ': NOT JUDGED, an arm is missing', None))
        else: J_.append((n, words, bool(f())))
    def over(n, x, y, rel, plus): return s(n, x) > s(n, y) * (1 + rel) and s(n, x) > s(n, y) + plus
    def more(n, x, y, rel, plus): p, q = C[(n, x)]['private'], C[(n, y)]['private']; return p > q * (1 + rel) and p > q + plus
    def same(n, today, off): add(n, '%s against %s' % (off, today), [(n, today), (n, off)], lambda: over(n, off, today, .05, .05) or more(n, off, today, .05, 1e8))
    one_map = lambda: s(5, 'first-keep') - s(3, 'edit-off'); M = [(5, 'first-keep'), (3, 'edit-off')]
    steps = sorted({k[1].split(', ', 1)[1] for k in C if k[0] == 1})
    for x, y in (('off', 'today'), ('keep', 'off'), ('row', 'keep'), ('marks', 'row')):
        for q in steps: add(1, '%s against %s, %s' % (x, y, q), [(1, x + ', ' + q), (1, y + ', ' + q)], lambda: over(1, x + ', ' + q, y + ', ' + q, .10, .001))
        if not steps: J_.append((1, '%s against %s: NOT JUDGED' % (x, y), None))
    add(2, 'corner-keep against corner-key', [(2, 'corner-keep'), (2, 'corner-key')] + M, lambda: s(2, 'corner-keep') > s(2, 'corner-key') + 1.25 * one_map())
    same(3, 'edit-today', 'edit-off')
    for x in ('edit-keep', 'switch'): add(3, x + ' against edit-off', [(3, x), (3, 'edit-off')], lambda: over(3, x, 'edit-off', .25, .1))
    for p in ('dfly', 'jav'): same(4, p + ' TIFF Relief 1, today', p + ' TIFF Relief 1, off')
    same(5, 'relief-on-today', 'relief-on-off')
    add(5, 'first-keep against relief-on-off', [(5, 'first-keep'), (5, 'relief-on-off')], lambda: over(5, 'first-keep', 'relief-on-off', .15, 0) or C[(5, 'first-keep')]['rise'] > C[(5, 'relief-on-off')]['rise'] + 2e8)
    same(6, 'strength-today', 'strength-off'); add(6, 'strength-keep against strength-off', [(6, 'strength-keep'), (6, 'strength-off')] + M, lambda: s(6, 'strength-keep') > s(6, 'strength-off') + 1.25 * one_map())
    for p in ('dfly', 'jav'):
        for f, r in (('TIFF', 0), ('TIFF', 1), ('HDR', 1)):
            k = '%s %s Relief %s, ' % (p, f, r); same(7, k + 'today', k + 'off')
            add(7, k + 'keep against off', [(7, k + 'keep'), (7, k + 'off')] + (M if r else []), lambda: s(7, k + 'keep') > s(7, k + 'off') + max(.1 * s(7, k + 'off'), .3) + (1.25 * one_map() if r else 0) or C[(7, k + 'keep')]['private'] > C[(7, k + 'off')]['private'] + 1.4e9)
    for f in ('TIFF', 'HDR'):
        for x in ('lasso256', 'stroke'): k = 'dfly %s Relief 1, ' % f; add(8, k + x + ' against keep', [(8, k + x), (8, k + 'keep')], lambda: over(8, k + x, k + 'keep', .25, .5) or C[(8, k + x)]['private'] > C[(8, k + 'keep')]['private'] + 2e8)
    add(9, 'clip-keep against clip-none', [(9, 'clip-keep'), (9, 'clip-none')] + M, lambda: over(9, 'clip-keep', 'clip-none', .25, 1.25 * one_map()))
    same(10, 'photos-today', 'photos-off'); add(10, 'photos-keep against photos-off', [(10, 'photos-keep'), (10, 'photos-off')] + M, lambda: s(10, 'photos-keep') > s(10, 'photos-off') + 1.25 * one_map())
    return J_
def table(rows, probes, wanted, spoilt=()):
    C = cells([r for r in rows if r['timing'] not in spoilt]); J_ = judge(C); L = ['| Timing | Arm | Samples | Median s | Least, most | Peak private GB | Rise GB | Peak working GB | Load before, after |', '| ---: | --- | ---: | ---: | --- | ---: | ---: | ---: | --- |']
    for n in TEN:
        b, z = probes.get((n, 'before')), probes.get((n, 'after')); load = '%s, %s' % tuple('%.0f %%' % p['load'] if p else 'not read' for p in (b, z)); want = wanted(n); have = [k for k in C if k[0] == n]
        for _, k in have:
            c, w = C[(n, k)], want.get(k, want.get(k.split(', ')[0], 0)); ok = c['n'] >= w
            L.append('| %d | %s | %s | %.3f | %.3f, %.3f | %.2f | %s | %.2f | %s |' % (n, k, c['n'] if ok else 'INCOMPLETE, %d of %d' % (c['n'], w), c['s'], c['low'], c['high'], c['private'] / 1e9, '' if c['rise'] is None else '%.2f' % (c['rise'] / 1e9), c['working'] / 1e9, load))
        for k in want:
            if not any(h == k or n == 1 and h.startswith(k + ', ') for _, h in have): L.append('| %d | %s | NOT TIMED, 0 of %d |  |  |  |  |  | %s |' % (n, k, want[k], load))
    L += ['', '| Timing | Compared | Verdict |', '| ---: | --- | --- |'] + ['| %d | %s | %s |' % (n, w, {True: '**REGRESSION**', False: 'within the limit', None: 'not judged'}[bad]) for n, w, bad in J_]
    return '\n'.join(L) + '\n', J_
def plan_words():
    for n, (what, photo, pair, start, stop, mem, bad) in TEN.items():
        print('%2d. %s\n    photograph:  %s\n    builds:      %s\n    clock:       from: %s; to: %s\n    peak memory: %s\n    regression:  %s\n    samples:     %s\n' % (n, what, photo, pair, start, stop, MEM[mem], bad, ', '.join('%s %d' % x for x in planned(n).items())))
def made_up():
    """Samples in which every arm takes what it should; the check then makes each arm slower or larger, one at a time."""
    base = {'edit': .5, 'switch': .5, 'relief': 1.5, 'first': 1.5, 'strength': 1.5, 'photos': 3., 'corner': 1., 'lasso': 1., 'clip': .5}; rows = []
    for n in TEN:
        for arm, k in planned(n).items():
            s = next((v for q, v in base.items() if arm.startswith(q)), 8. if 'TIFF' in arm else 60.) if n != 1 else .012
            s += 1. if arm == 'strength-keep' or ' Relief 1' in arm and arm.endswith(('keep', 'lasso256', 'stroke')) else 1. if arm == 'photos-keep' else 0
            for step in (('drag latency p95', 'drag frame_time p95') if n == 1 else ('x',)): rows += [dict(timing=n, arm=arm, step=step, seconds=s, private=4e9, before=3e9 if n in (3, 5, 6, 10) else 0, working=3e9, counted=True)] * k
    return rows
def rehearse():
    """One launch of each script through `samples`, the run's own path. The seconds are thrown away before anything is kept or shown."""
    import exports, lock, psutil, smooth, waits
    psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS); smooth.CHECK = False; kept = (smooth.plan, exports.plan, waits.plan, exports.one); want, rows = {n: planned(n) for n in TEN}, []
    smooth.plan = lambda n: [({1: 'off', 9: 'clip-keep'}[n], True)]; exports.plan = lambda n: [('dfly', 'hdr', 1, 'stroke')]; waits.plan = lambda n: [('edit-off', 1, 0)]; exports.one = lambda *c: kept[3](*c, small=True)
    try:
        with lock.held('timings rehearsal', 14.0):
            for n in (1, 3, 8, 9): samples(n, lambda r: rows.append(dict(r, timing=n, seconds=0.)), lambda: None)
    finally: smooth.CHECK = True; smooth.plan, exports.plan, waits.plan, exports.one = kept
    C = cells(rows); text = table(rows, {}, want.get)[0]
    return all(k in want[n] or k.split(', ')[0] in want[n] for n, k in C) and {n for n, _ in C} == {1, 3, 8, 9} and all(c['private'] > 6e8 for c in C.values()) and text.count('INCOMPLETE') == len([1 for n, k in C]), sorted(C)
def check():
    import gate
    good = True
    def must(w, ok): nonlocal good; good = good and ok; print(('ok    ' if ok else 'WRONG ') + w, flush=True)
    rows = made_up(); t, j = table(rows, {}, planned); must('samples as they should be: no regression, every comparison judged (%d)' % len(j), all(bad is False for *_, bad in j)); must('no arm is called incomplete', 'INCOMPLETE' not in t and 'NOT TIMED' not in t)
    missed = []
    for n in TEN:
        for arm in planned(n):
            if arm.endswith('today') or arm in ('lasso', 'corner-key', 'clip-none') or n == 8 and arm.endswith((', off', ', keep')): continue      # what others are held against, or is only reported
            slow = table([dict(r, seconds=r['seconds'] * 3 + 5) if (r['timing'], r['arm']) == (n, arm) else r for r in rows], {}, planned)[1]
            if not any(bad and m == n for m, _, bad in slow): missed.append((n, arm))
    must('each arm made slower is called a regression in its own timing', not missed); print('      missed:', missed) if missed else None
    big = [(n, a) for n, a in ((3, 'edit-off'), (4, 'dfly TIFF Relief 1, off'), (5, 'first-keep'), (6, 'strength-off'), (7, 'jav HDR Relief 1, keep'), (8, 'dfly TIFF Relief 1, stroke'), (10, 'photos-off'))
           if not any(bad and m == n for m, _, bad in table([dict(r, private=r['private'] + 2e9) if (r['timing'], r['arm']) == (n, a) else r for r in rows], {}, planned)[1])]
    must('2 GB more in an arm is called a regression', not big); print('      missed:', big) if big else None
    t, j = table(rows[:-1], {}, planned); must('one sample short is called INCOMPLETE', 'INCOMPLETE' in t)
    t, j = table(rows, {}, planned, {5}); must('a spoilt timing is NOT TIMED, and what leans on it is not judged', '| 5 | first-keep | NOT TIMED' in t and any(b is None for n, _, b in j if n == 6))
    P = dict(idle_s=900, wow=0); flag = gate.QUIET
    class Up: exists = staticmethod(lambda: True)
    class Down: exists = staticmethod(lambda: False)
    try:
        gate.QUIET = Up; must('away, no game, flag up: the gate opens', not gate.why_not(P)); must('299 s idle: refused', bool(gate.why_not(dict(P, idle_s=299)))); must('the game runs: refused', bool(gate.why_not(dict(P, wow=1))))
        gate.QUIET = Down; must('flag down: refused', bool(gate.why_not(P)))
    finally: gate.QUIET = flag
    if not flag.exists():
        r = subprocess.run([sys.executable, __file__, WORD], capture_output=True, text=True); must('the command itself, without the flag: ' + (r.stderr.strip().splitlines() or ['?'])[-1], r.returncode != 0 and 'no timing is started' in r.stderr)
    for f in ('waits.py', 'exports.py', 'smooth.py') if '--table-only' not in sys.argv else ():
        r = subprocess.run([sys.executable, str(pathlib.Path(__file__).with_name(f)), '--check'], capture_output=True, text=True); lines = (r.stdout + r.stderr).strip().splitlines()
        print('\n'.join('      ' + l for l in lines if not l.startswith(('call', 'launched', 'shutdown')))); must(f + ' --check', r.returncode == 0)
    if '--table-only' not in sys.argv:
        ok, names = rehearse(); must('one launch of each script through the run itself lands in its place in the table: %s' % names, ok)
    return good
def run():
    import common, gate, psutil
    with gate.slot('timings') as first:
        psutil.Process().nice(psutil.NORMAL_PRIORITY_CLASS); common.PRIORITY = 0x20      # nothing here runs at the low priority of the checks
        A = pathlib.Path('G:/strehl-work/qf-keyarea/timings') / time.strftime('%Y%m%d-%H%M%S'); A.mkdir(parents=True); rows, probes, spoilt, why = [], {}, set(), None
        builds = {str(p): common.sha(p)[:16] for p in (common.TODAY, common.TODAY.with_name('strehl-cli.exe'), common.NEW, common.S / 'new-cli.exe')}
        (A / 'builds.json').write_text(json.dumps(dict(builds=builds, first=first), indent=1)); log = open(A / 'samples.jsonl', 'a', encoding='utf-8')
        def put(p, w): p['when'] = time.strftime('%H:%M:%S'); probes[w] = p; log.write(json.dumps(dict(probe=list(w), **p)) + '\n'); log.flush(); return gate.why_not(p)
        for n in TEN:
            no = put(gate.probe(), (n, 'before'))
            if no: why = '; '.join(no); break
            def keep(r, n=n): r['timing'] = n; rows.append(r); log.write(json.dumps(r) + '\n'); log.flush()
            try: samples(n, keep, gate.still)
            except gate.Stopped as x: why = str(x); spoilt.add(n)
            except Exception as x: why = 'timing %d broke: %s' % (n, str(x)[:300]); spoilt.add(n)
            no = put(gate.probe(), (n, 'after'))
            if no: spoilt.add(n); why = why or '; '.join(no)
            print('timing', n, 'not counted: ' + why if n in spoilt else 'taken', flush=True)
            if why: break
        text = table(rows, probes, planned, spoilt)[0]
        head = 'Programs: %s.\n%s\n' % (', '.join('`%s` %s' % (pathlib.Path(k).parent.name + '/' + pathlib.Path(k).name, v) for k, v in builds.items()), 'STOPPED EARLY: %s. What is not in the table was not timed.\n' % why if why else '')
        (A / 'table.md').write_text(head + text, encoding='utf-8'); print(head + text + str(A / 'table.md'))
        raise SystemExit(1 if why else 0)
if __name__ == '__main__':
    a = sys.argv[1:]
    if a == ['--plan']: plan_words()
    elif a[:1] == ['--check']: fine = check(); print('timings.py: all as it says:', fine); raise SystemExit(0 if fine else 1)
    elif a == [WORD]: run()
    else: raise SystemExit(__doc__)
