"""The two items that the slot left open; only on the root's written word and under its quiet flag. Rules of every cell: night26.py's own.

    python -B more26.py --word

export   HDR without a plate, six more runs a side: 24, 26, 26, 24, and so on.
cpu      the dragonfly on the CPU fold: 26, 24, 24, 26. Before every run the program's kept folder is put back to one same state, in which
         the first pass's measurements are kept; so every run folds one pass. Checked: one fold in the trace, and the folder after the run.
Through every cell busy.py names the other programs over one core (busy.jsonl).
Readings fixed before. HDR, nine runs a side: closed if the difference is under 1 %, or under 2 SE with SE <= 1 %; a cost if over 1 % and over 2 SE;
else not resolved. cpu: a cost only if 26 is slower by over 1 % in both new pairs; else "no CPU-fold cost shown in four pairs".
"""
import hashlib, json, shutil, sys, time      # noqa: E401
import psutil
import busy, lane26 as L, night26 as N, time26 as T      # noqa: E401

CELLS = [('export', 'HDR', a, 4 + i // 2) for i, a in enumerate(('c24', 'c26', 'c26', 'c24') * 3)]
CELLS += [('cpu', 'dfly', 'c26', 3), ('cpu', 'dfly', 'c24', 3), ('cpu', 'dfly', 'c24', 4), ('cpu', 'dfly', 'c26', 4)]
assert len({c for c in CELLS}) == 16
LOG = L.S / 'busy.jsonl'


def content(d):
    return {str(p.relative_to(d)): hashlib.sha256(p.read_bytes()).hexdigest()[:16] for p in sorted(d.rglob('*')) if p.is_file()}


def one(c):
    tag, changed = '-'.join(map(str, c)), None
    if c[0] == 'cpu':
        live = L.S / 'cache' / ('t-dflycpu-' + ('c24' if c[2] == 'c24' else 'unset'))
        same = live.with_name(live.name + '-same')
        if not same.exists():
            shutil.copytree(live, same)
        shutil.rmtree(live)
        shutil.copytree(same, live)
    with busy.Busy() as b:
        r = N.cell(*c)
    if c[0] == 'cpu':
        was, now = content(same), content(live)
        changed = sorted(k for k in was.keys() | now.keys() if was.get(k) != now.get(k))
    folds = sum(x.startswith('fold trace') for x in r['trace'])
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(json.dumps(dict(tag=tag, folds=folds, kept_changed=changed) | b.report()) + '\n')
    if c[0] == 'cpu' and folds != 1:
        raise N.Stop('%s folded %d passes, not one' % (tag, folds))


def main():
    if '--word' not in sys.argv or not L.QUIET.exists():
        raise SystemExit("refused: only on the root's written word and under its quiet flag")
    assert L.sha(T.EXE).startswith(T.WANT) and L.sha(T.C24).startswith(T.WANT24), 'not the programs under test'
    L.LOCK.mkdir()
    (L.LOCK / 'owner.txt').write_text('%s more pid %d %s\n' % (L.LANE, psutil.Process().pid, time.strftime('%Y-%m-%d %H:%M:%S')))
    why = 'complete'
    try:
        for c in CELLS:
            if '-'.join(map(str, c)) not in {r['tag'] for r in N.rows() if r['exit'] == 0 and not r['stopped'] and r['equal'] is not False}:
                one(c)
    except N.Stop as e:
        why = str(e)
    finally:
        (L.LOCK / 'owner.txt').unlink(missing_ok=True)
        L.LOCK.rmdir()
    L.note('more ends: ' + why)
    return 0 if why == 'complete' else 3


if __name__ == '__main__':
    sys.exit(main())
