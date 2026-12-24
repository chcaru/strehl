"""Where two programs spend their CPU time on the same later render: time25b.py's render with sample.py beside it.
    python -B prof25.py <batch> --word     (only on the root's word, under its flag; the lock is taken as in time25.py)
Writes prof/<tag>.json: cycles by address, the program's load address and the modules."""
import json, os, pathlib, sys, threading, time      # noqa: E401
import psutil
import sample, time25b as T      # noqa: E401
L, S = T.L, T.S
T.OUT = S / 'timing-p'
def one(*j):      # noqa: E302
    got = {}
    def watch():      # noqa: E306
        me = os.getpid()
        while 'end' not in got:
            c = [p for p in psutil.Process(me).children() if p.name().lower() == 'strehl-cli.exe']
            if c:
                try:
                    time.sleep(1.5); got['mod'] = sample.modules(c[0].pid)      # noqa: E702
                    got['hits'], got['rounds'] = sample.run(c[0].pid, '', 0.02, lambda: not c[0].is_running())
                except Exception as e:
                    got['error'] = repr(e)
                return
            time.sleep(.05)
    t = threading.Thread(target=watch); t.start()      # noqa: E702
    try:
        return T.one(*j)
    finally:
        got['end'] = 1; t.join()      # noqa: E702
        (S / 'prof').mkdir(exist_ok=True)
        (S / 'prof' / (T.tag_of(j) + '.json')).write_text(json.dumps({'hits': {hex(k): v for k, v in got.get('hits', {}).items()}, 'rounds': got.get('rounds'), 'modules': got.get('mod'), 'error': got.get('error')}))
if __name__ == '__main__':      # noqa: E305
    if '--word' not in sys.argv or not L.QUIET.exists():
        raise SystemExit("refused: only on the root's written word and under its quiet flag")
    jobs = [j for j in (x.split('#')[0].split() for x in open(sys.argv[1], encoding='utf-8')) if j]
    T.OUT.mkdir(exist_ok=True)
    L.LOCK.mkdir()
    (L.LOCK / 'owner.txt').write_text('%s profile pid %d\n' % (L.LANE, os.getpid()))
    try:
        left, why = T.batch(jobs, set(), one)
        L.note('profile batch %s ends%s; left: %s' % (sys.argv[1], ' early: ' + why if why else '', left or 'nothing'))
    finally:
        (L.LOCK / 'owner.txt').unlink(missing_ok=True); L.LOCK.rmdir()      # noqa: E702
