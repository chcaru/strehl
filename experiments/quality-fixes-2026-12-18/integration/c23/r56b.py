"""Candidate 23, rule 56: the saved per-photograph state, candidate 23 -> candidate 22 -> candidate 23, in real desktops.

    python -I r56b.py r56b <fresh work dir>

What writes the record is the Library: painting a subject's card asks for the record of each of its stacks' newest
saved render, and a worker replays that render's log and saves depth-signatures.json beside the catalogue. So each
session opens a desktop with a window on the Library, on a scratch catalogue, scratch settings and state.

Runs in the scratch catalogue: copies of library run folders whose render.log and evidence.strehl are replaced by
those of candidate 23's own render of the same capture (so the log carries the Q60 fields, as after a re-stack).
  1   candidate 23, catalogue {A}: writes the file.
  2   candidate 22, catalogue {A, B}, a copy of 1's file: must keep A, compute B, and rewrite the file.
  3   candidate 23, catalogue {A, B, C}, a copy of 2's file: must keep A and B, compute C, and rewrite the file.
  N   negative control: candidate 22, catalogue {A}, 1's file with its format number changed: must NOT keep A.
"Kept" is shown by the entry's own compute time: a file that was not read is computed again, with a new time.
In 1, 2 and 3 the photograph of A is then opened, its checks and recipe read back, and Relief set to a new value
that the next build must find.
"""
import json
import pathlib
import shutil
import subprocess
import sys
import time

import psutil

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import desk23 as D  # noqa: E402  (reads sys.argv: phase and work folder)

R, work, copies, exports = D.R, D.work, D.copies, D.exports
WORKDIR = pathlib.Path(r'C:\strehl-scratch\impl\integration\c23\renders\work')
LIB = D.RUN.parent
A = ('strehl-1797767951276-29528-0', 'ggs-c23-gpu', 78)
B = ('strehl-1797718986535-79188-0', 'dfly-c23-gpu', 75)
C = ('strehl-1797683000194-2892-1', 'gw-c23-gpu', 68)
RECORD = 'depth-signatures.json'


def setup():
    for d in (D.local, exports, copies):
        d.mkdir(parents=True)
    for name, render, _ in (A, B, C):
        dst = copies / name
        dst.mkdir()
        for p in sorted((LIB / name).iterdir()):
            if p.is_file() and (name == A[0] or p.name in ('result.tiff', 'result.strehl-edits.json')):
                shutil.copy2(p, dst / p.name)
        shutil.copyfile(WORKDIR / render / 'stack.log', dst / 'render.log')
        shutil.copyfile(WORKDIR / render / 'evidence.strehl', dst / 'evidence.strehl')
    shutil.copyfile(r'C:\strehl-scratch\impl\integration\c23\desk\export-presets.json', work / 'export-presets.json')
    (work / 'capture.json').write_text(json.dumps({
        'controller': 'http://127.0.0.1:9', 'pairing_key': '0' * 48, 'lan': '127.0.0.0/8',
        'receiver_config': str(work / 'receiver.json')}), encoding='utf-8')


def catalogue(tag, runs, record=None):
    d = work / ('cat-' + tag)
    d.mkdir()
    r = subprocess.run([sys.executable, '-I', D.MINCAT, str(D.SETTINGS / 'projects.json'), str(copies),
                        str(d / 'c.projects.json')] + [x[0] for x in runs], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError('mincatalog %s' % r.stderr[-300:])
    shutil.copyfile(work / 'export-presets.json', d / 'export-presets.json')
    if record is not None:
        (d / RECORD).write_bytes(record)
    return d


def entries(raw):
    d = json.loads(raw)
    return {pathlib.PureWindowsPath(k).name: v for k, v in d['runs']}


def session(tag, exe, cat, names, relief=None):
    """Open the Library, wait until the record file holds every run of `names`, then open A and read it back."""
    out = {'exe_sha256': R.sha(exe)}
    s = work / ('session-' + tag) / 'ready.json'
    s.parent.mkdir()
    rec = cat / RECORD
    first = rec.read_bytes() if rec.exists() else None
    cmd = [str(exe), '--agent', '--agent-session-out', str(s), '--route', 'library', '--catalog',
           str(cat / 'c.projects.json'), '--output-dir', str(work / 'out'), '--agent-grant', str(copies),
           '--agent-grant', str(exports), '--capture-settings', str(work / 'capture.json')]
    D.guard()
    with open(s.parent / 'desktop.log', 'ab') as f:
        p = subprocess.Popen(cmd, env=D.env, stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT)
    D.log('%s started pid %d' % (tag, p.pid))
    try:
        t0, last = time.time(), time.time()
        while True:
            if p.poll() is not None:
                raise RuntimeError('%s exited %s' % (tag, p.returncode))
            if time.time() - last > 10:
                last = time.time()
                D.guard()
            if rec.exists() and rec.read_bytes() != first:
                try:
                    now = entries(rec.read_bytes())
                except ValueError:
                    now = {}
                if all(n in now for n in names):
                    break
            if time.time() - t0 > 180:
                out['record'] = 'not written within 180 s'
                break
            time.sleep(1)
        out['record_after_s'] = round(time.time() - t0, 1)
        time.sleep(7)  # past the 5 s save throttle
        if relief is not None:
            D.call(exe, s, {'operation': 'select_stack', 'id': A[2]})
            snap = D.wait_for(exe, s, lambda x: x.get('photo_ready') and x.get('active_stack') == A[2], 240,
                              '%s photograph open' % tag)
            time.sleep(2)
            _, snap = D.snap(exe, s)
            out['relief_found'] = snap.get('relief')
            out['relief_held'] = snap.get('relief_held')
            out['development'] = snap.get('development')
            out['checks'] = (snap.get('diagnostics') or {}).get('checks')
            out['error'] = snap.get('error')
            D.call(exe, s, {'operation': 'set_relief', 'strength': relief})
            time.sleep(8)
            _, snap = D.snap(exe, s)
            out['relief_set'] = snap.get('relief')
    finally:
        # A session with a window refuses `shutdown`: ask its window to close (no force), by its own pid.
        if p.poll() is None:
            subprocess.run(['taskkill', '/PID', str(p.pid)], capture_output=True, text=True)
            try:
                out['exit'] = p.wait(timeout=40)
                out['closed'] = 'by its window'
            except subprocess.TimeoutExpired:
                for q in (psutil.Process(p.pid).children(recursive=True) + [psutil.Process(p.pid)]):
                    q.kill()
                out['closed'] = 'stopped by its pid'
        D.log('%s closed: %s exit %s' % (tag, out.get('closed'), out.get('exit')))
    out['log_tail'] = (s.parent / 'desktop.log').read_text(encoding='utf-8', errors='replace')[-600:]
    out['raw'] = rec.read_bytes().decode('utf-8') if rec.exists() else None
    return out


def without_q60(entry):
    e = json.loads(json.dumps(entry))
    fig = (e.get('record') or {}).get('figures') or {}
    return e, {k: fig.pop(k, None) for k in ('restore_from', 'restore_fit')}


def main():
    if work.exists() and any(work.iterdir()):
        raise SystemExit('work folder not empty')
    work.mkdir(parents=True, exist_ok=True)
    lib_before = {x[0]: R.listing(LIB / x[0]) for x in (A, B, C)}
    setup()
    c23, c22 = D.C23 / 'Strehl.exe', D.C22 / 'Strehl.exe'
    res = {}
    ticket = R.acquire('r56b')
    try:
        r1 = res['1-c23'] = session('1-c23', c23, catalogue('1', [A]), [A[0]], relief=0.8)
        f1 = r1['raw'].encode()
        r2 = res['2-c22'] = session('2-c22', c22, catalogue('2', [A, B], f1), [A[0], B[0]], relief=0.4)
        f2 = r2['raw'].encode()
        r3 = res['3-c23'] = session('3-c23', c23, catalogue('3', [A, B, C], f2), [A[0], B[0], C[0]], relief=0.0)
        bad = json.loads(f1)
        bad['format'] = 999
        n = res['N-c22'] = session('N-c22', c22, catalogue('N', [A], json.dumps(bad).encode()), [A[0]])
        e1, e2, e3, en = (entries(x['raw']) for x in (r1, r2, r3, n))
        a1, q1 = without_q60(e1[A[0]])
        a2, q2 = without_q60(e2[A[0]])
        a3, q3 = without_q60(e3[A[0]])
        b2, qb2 = without_q60(e2[B[0]])
        b3, qb3 = without_q60(e3[B[0]])
        c3, qc3 = without_q60(e3[C[0]])
        res['verdict'] = {
            '1: c23 wrote the Q60 fields': q1,
            '2: c22 kept A unchanged but for Q60 (same compute time)': a1 == a2,
            '2: Q60 fields of A after c22 rewrote the file': q2,
            '2: B computed by c22, Q60 fields': qb2,
            '3: c23 kept A (as c22 wrote it)': a3 == a2 and q3 == q2,
            '3: c23 kept B (as c22 wrote it)': b3 == b2 and qb3 == qb2,
            '3: C computed by c23, Q60 fields': qc3,
            'compute times': {'A': [a1['computed'], a2['computed'], a3['computed']],
                              'B': [b2['computed'], b3['computed']], 'C': c3['computed']},
            'N: refused file is computed again (time differs)': en[A[0]]['computed'] != a1['computed'],
            'relief found (set before)': [r1['relief_found'], (r2['relief_found'], 0.8), (r3['relief_found'], 0.4)],
            'recipe equal 1=2=3': r1['development'] == r2['development'] == r3['development'],
            'checks equal 1=3': r1['checks'] == r3['checks'],
            'checks differing c23 against c22': [(x, y) for x, y in zip(r1['checks'], r2['checks']) if x != y],
            'check counts': [len(x['checks']) for x in (r1, r2, r3)],
            'errors': [x.get('error') for x in (r1, r2, r3)],
        }
        D.log(json.dumps(res['verdict'], indent=1))
    except Exception as ex:  # reported, never hidden
        res['failed'] = repr(ex)
        D.log('FAILED %r' % ex)
    finally:
        R.release(ticket)
    res['library runs unchanged'] = all(lib_before[k] == R.listing(LIB / k) for k in lib_before)
    (work / 'result.json').write_text(json.dumps(res, indent=1), encoding='utf-8')
    D.log('library runs unchanged: %s' % res['library runs unchanged'])
    return 4 if 'failed' in res else 0


if __name__ == '__main__':
    sys.exit(main())
