"""After the install: later device renders of the dragonfly, sampled: the installed command line twice, then the package's. One turn in the queue.
Scratch LOCALAPPDATA, kept folder and outputs; the desktop is not started."""
import json, os, pathlib      # noqa: E401
import busy, lane26 as L, night26 as N, time26 as T      # noqa: E401

INST = os.path.join(os.environ['LOCALAPPDATA'], 'Programs', 'Strehl', 'strehl-cli.exe')
assert L.sha(INST) == L.sha(T.EXE), 'not the package'
N.EXE['ins'], N.ROWS = INST, L.S / 'after.jsonl'
N.ready = lambda need: T.probe()[0]      # a proof, not a timing slot: no quiet flag asked for
held = L.acquire('after-install', 27)
try:
    for arm, k in (('ins', 1), ('ins', 2), ('c26', 9)):
        with busy.Busy() as b:
            N.cell('settle', 'dfly', arm, k)
        L.note('beside it: ' + json.dumps({x: b.report()[x] for x in ('own_cores', 'others_cores', 'unseen_cores')}))
except N.Stop as e:
    L.note('after-install stopped: %s' % e)
finally:
    L.release(held)
L.note('after-install ends')
