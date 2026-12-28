"""One real case of the third round, whole, by calls of the bench alone: four places of the green scarab, mended, finished, written as files, and asked.

    python -B case.py <a new folder>

Three of them had stopped in the middle of something, and one had dimmed two specks. Read: the kept window, the merge of the newer final, and the answers that were given
when it was finished. Written: the folder, and what `through` keeps in BENCH_STORE. Two turns on the graphics card."""
import pathlib
import sys
sys.argv[1:] = sys.argv[1:] or ['']
from importlib import import_module                                             # noqa: E402
import json                                                                     # noqa: E402
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
L = import_module('lines-3')
from bench import fallen, finish, fold, lost, nearer, render, stack, through, windows     # noqa: E402
MIX = pathlib.Path('G:/strehl-work/qf-scarabglints/mixed-final/master.tiff')
WORDS = pathlib.Path('G:/strehl-work/qf-scarabglints/final/answers.json')
AFTER = {'STREHL_GLINT_LAYER_RING': 'layer', 'STREHL_GLINT_LAYER_CONSERVE': '3'}
to = pathlib.Path(sys.argv[1])
to.mkdir()

w, v = L.opened('three'), L.merge('three')
found = lost(w, at='grid', master=v, most=None)
some = found.only(*(k for k, p in enumerate(found.places) if (p.x, p.y) in (L.MEND, *L.CUT['three'])))
L.room()
with render.held('tb-near2, one real case', need=14):
    a = fold(w, L.ONE, inside=some, into=v, filled_by=w.build)
print(a)
some.sheet(to / 'merge.png', after=a)

L.room()
with render.held('tb-near2, one real case', need=14):
    f = finish(w, AFTER, light=a, measured=L.KEPT / L.WINDOWS['three'] / 'finish.json', camera='ILCE-7CR:100', filled_by=w.build)
S, said = stack(str(MIX)), json.loads(WORDS.read_text('utf-8'))
try:
    t = through('green-scarab-a2', on=S, **said)
except Exception:                                                               # it takes no word before it has asked
    try:
        t = through('green-scarab-a2', on=S)
    except Exception as why:
        print(type(why).__name__, 'and the answers that were given are given again')
        t = through('green-scarab-a2', on=S, **said)
new = t.lay((w, f, a.laid))
print(new)
print('files:', [p.name for p in new.files(to / 'files')])
fell = fallen(t, new, shots=w)
print(fell)
if len(fell):
    fell.save(to / 'fallen.png')
print(nearer(t, new, a, shots=w))
for x, y in L.SPECKS[:2]:                                                       # line B in the finished picture: steps of 255, old and new
    i, j = y - t.corner[1], x - t.corner[0]
    s = L.np.s_[i - 20:i + 21, j - 20:j + 21]
    print(f'{x},{y} red green blue:', *(L.high(L.np.asarray(v.codes[s], L.np.float32) / 257, x, y).round(1) for v in (t, new)))
for (x, y), mend in L.CUT['three'].items():                                     # line C: how much of what lies round the place that was cut is in the mend now
    i, j = y - w.where(0, 0)[1], x - w.where(0, 0)[0]
    print(f'{x},{y}: the mask of the mend has {a.laid[i - 6:i + 7, j - 6:j + 7].mean():.2f} of the 13 px round it')
print(windows(S, L.KEPT))
