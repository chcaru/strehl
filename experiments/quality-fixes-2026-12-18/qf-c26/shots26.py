"""Candidate 26, the desktop checks that need no window: every instance is headless or offscreen, through strehl-control.py.

    python -B shots26.py shots <fresh work dir>

Everything is scratch: LOCALAPPDATA, catalogue, settings (controller 127.0.0.1:9, so no host, camera, lamp or plug can be
reached), results. One queue ticket and the lock for the whole phase (run26.acquire).
1. Offscreen pictures of Capture from the light warning's three fixtures.
2. A headless desktop imports night 11's close-up (read only) and stacks it with its own engine, alignment and limits; the
   master must be cc01f466, and the checks are read back.
3. An offscreen picture of the Stack station on that render, so the Checks rows are seen.
4. Rule 56, the saved run record: an offscreen Library of candidate 26 on that render's catalogue writes
   depth-signatures.json; candidate 24 opens a copy of the catalogue and the file; candidate 26 opens what 24 left.
"""
import json, pathlib, shutil, sys, time      # noqa: E401

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import desk26 as D      # noqa: E402   (reads sys.argv: phase and work folder)

R, work = D.R, D.work
RUN = pathlib.Path('C:/strehl-scratch/impl/rig/caps/night11/product/stack-1797591159745-115392')
REC = 'depth-signatures.json'
UI, OLD = D.NEW / 'Strehl.exe', D.OLD / 'Strehl.exe'
work.mkdir(parents=True)
D.local.mkdir()
png = work / 'png'
png.mkdir()
settings = work / 'capture.json'
settings.write_text(json.dumps({'controller': 'http://127.0.0.1:9', 'pairing_key': '0' * 48, 'lan': '127.0.0.0/8',
                                'receiver_config': str(work / 'receiver.json')}), encoding='utf-8')
(work / 'receiver.runs.json').write_text('{}', encoding='utf-8')
out = {'ui_sha256': R.sha(UI), 'old_sha256': R.sha(OLD), 'shots': {}}


def shot(name, exe, cat, *args):
    s = work / ('session-' + name) / 'ready.json'
    s.parent.mkdir()
    rc, o, e = D.ctl(exe, s, 'screenshot', '--png', str(png / (name + '.png')), '--catalog', str(cat), '--capture-settings', str(settings),
                     *args, timeout=240)
    out['shots'][name] = {'exit': rc, 'err': e.strip()[-300:]}
    D.log('%s exit %d %s' % (name, rc, e.strip()[-200:]))


def cat(tag, src=None, record=None):
    d = work / ('cat-' + tag)
    d.mkdir()
    if src:
        shutil.copyfile(src, d / 'c.projects.json')
    if record:
        shutil.copyfile(record, d / REC)
    return d / 'c.projects.json'


def record(d):
    p = d.parent / REC
    return {pathlib.PureWindowsPath(k).name: v for k, v in json.loads(p.read_text(encoding='utf-8'))['runs']} if p.exists() else None


before = R.listing(RUN)
ticket = R.acquire('shots')
try:
    for fixture in ('flight', 'flight+light', 'flight+light-done'):
        shot('capture-' + fixture.replace('+', '-'), UI, cat(fixture.replace('+', '-')), '--route', 'capture', '--capture-fixture', fixture, '--size', '1680x1050')
    session = work / 'session-stack' / 'ready.json'
    session.parent.mkdir()
    c = cat('stack')
    rc, o, e = D.ctl(UI, session, 'launch', '--source', str(RUN), '--output-dir', str(work / 'results'), '--catalog', str(c), '--capture-settings',
                     str(settings), timeout=180)
    out['launch'] = [rc, e.strip()[-300:]]
    try:
        t0, started = time.time(), None
        while rc == 0 and time.time() - t0 < 600:
            time.sleep(4)
            D.guard()
            _, s = D.snap(UI, session)
            act = s.get('activities') or {}
            if started is None:
                if D.call(UI, session, {'operation': 'start_stack'}) == 0:
                    started = time.time()
                continue
            if not act.get('current') and time.time() - started > 20 and list((work / 'results').glob('*/master.tiff')):
                break
        out['checks'] = (s.get('diagnostics') or {}).get('checks')
        out['error'] = s.get('error')
    finally:
        D.shut(UI, session)
    masters = sorted((work / 'results').glob('*/master.tiff'))
    out['masters'] = {m.parent.name: R.sha(m)[:16] for m in masters}
    D.log('masters %s' % out['masters'])
    if masters:
        shot('stack-checks', UI, cat('checks', c), '--open-run', str(masters[-1].parent), '--route', 'stack', '--size', '1680x1400')
        a = cat('r56-1-c26', c)
        shot('library-1-c26', UI, a, '--route', 'library', '--size', '1680x1050')
        one = record(a)
        b = cat('r56-2-c24', a, a.parent / REC if one else None)
        shot('library-2-c24', OLD, b, '--route', 'library', '--size', '1680x1050')
        two = record(b)
        d = cat('r56-3-c26', b, b.parent / REC if two else None)
        shot('library-3-c26', UI, d, '--route', 'library', '--size', '1680x1050')
        three = record(d)
        out['r56'] = {'runs': [sorted(x) if x else x for x in (one, two, three)], '1 = 2': one == two, '2 = 3': two == three,
                      'computed': [[v.get('computed') for v in x.values()] if x else None for x in (one, two, three)]}
except Exception as ex:
    out['failed'] = repr(ex)
    D.log('FAILED %r' % ex)
finally:
    R.release(ticket)
out['run_unchanged'] = before == R.listing(RUN)
(work / 'result.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
D.log(json.dumps({k: out.get(k) for k in ('masters', 'r56', 'run_unchanged', 'failed')}))
