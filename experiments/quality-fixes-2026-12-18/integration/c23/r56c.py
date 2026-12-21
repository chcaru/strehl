"""Candidate 23, rule 56, second part: is the other build's record file READ and KEPT?

    python -I r56c.py r56c <fresh work dir>

Part one (r56b) could not tell: a card painted in the first frame asks for its record before the file is loaded, and
that request is replayed even when the file then brings the record (depth-signature.rs: want() before load, poll()
pops without asking again). So here the runs under test are in the file but NOT in the opened catalogue: nothing asks
for them, and they can only be in the rewritten file if the build read them.
  2  c22, catalogue {B}, the file c23 wrote for A      -> A must survive, with c23's compute time
  3  c23, catalogue {C}, the file c22 wrote in 2 (A, B) -> A and B must survive exactly
  N  c22, catalogue {B}, 2's input with another format  -> A must be gone (the check can fail)
  S  c22, catalogue {A}, a file c22 itself wrote        -> A computed again: part one's replays are not candidate 23's
"""
import json, pathlib, shutil, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import r56b as M
P = pathlib.Path(r'C:\strehl-scratch\impl\integration\c23\r56b')
D, R, work = M.D, M.R, M.work
work.mkdir(parents=True)
M.copies = P / 'copies'
D.local.mkdir(); M.exports.mkdir()
for f in ('export-presets.json', 'capture.json'): shutil.copyfile(P / f, work / f)
one = json.loads((P / 'result.json').read_text(encoding='utf-8'))['1-c23']['raw']
A, B, C = M.A, M.B, M.C
c23, c22 = D.C23 / 'Strehl.exe', D.C22 / 'Strehl.exe'
out = {}
t = R.acquire('r56c')
try:
    r2 = M.session('2', c22, M.catalogue('2', [B], one.encode()), [B[0]])
    r3 = M.session('3', c23, M.catalogue('3', [C], r2['raw'].encode()), [C[0]])
    bad = json.loads(one); bad['format'] = 999
    n = M.session('N', c22, M.catalogue('N', [B], json.dumps(bad).encode()), [B[0]])
    only = json.loads(r2['raw']); only['runs'] = [x for x in only['runs'] if A[0] in x[0]]
    s = M.session('S', c22, M.catalogue('S', [A], json.dumps(only).encode()), [A[0]])
    e1, e2, e3, en, es = (M.entries(x) for x in (one, r2['raw'], r3['raw'], n['raw'], s['raw']))
    a1, q1 = M.without_q60(e1[A[0]]); a2, q2 = M.without_q60(e2.get(A[0], {}))
    out['verdict'] = {
        '2: c22 kept c23 entry A, all but Q60': a1 == a2, 'A Q60 before, after c22 rewrote': [q1, q2],
        '3: c23 kept c22 entries A and B exactly': e3.get(A[0]) == e2.get(A[0]) and e3.get(B[0]) == e2[B[0]],
        '3: C has Q60': M.without_q60(e3[C[0]])[1],
        'N: A gone when the file is refused': A[0] not in en,
        'S: c22 recomputes its own A': es[A[0]]['computed'] != e2[A[0]]['computed'],
        'S: the replay gives the same record': es[A[0]]['record'] == e2[A[0]]['record'],
        'runs in files': [sorted(x) for x in (e1, e2, e3, en, es)],
        'exits': [x.get('exit') for x in (r2, r3, n, s)]}
    old = json.loads((P / 'result.json').read_text(encoding='utf-8'))
    x, y, z = (M.entries(old[k]['raw'])[A[0]] for k in ('1-c23', '2-c22', '3-c23'))
    out['part one: A replayed by c23 again carries Q60 and equals its first record'] = x['record'] == z['record']
    out['part one: A replayed by c22, fields other than Q60 and the restoration row that differ'] = [
        k for k in x['record'] if k != 'figures' and x['record'][k] != y['record'].get(k)] + [
        k for k in x['record']['figures'] if x['record']['figures'][k] != y['record']['figures'].get(k)]
    D.log(json.dumps(out, indent=1))
except Exception as ex:
    out['failed'] = repr(ex); D.log('FAILED %r' % ex)
finally:
    R.release(t)
(work / 'result.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
sys.exit(4 if 'failed' in out else 0)
