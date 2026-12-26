"""The review's two numbers at the beetle's veils: green, the middle of 40 px.   python -B mine.py same40 beetle"""
from common import *
from folds import inner, load
name = sys.argv[1]
w = inner(name)
X, Y = w.where(0, 0)
for x, y, his in ((4208, 3504, (54.1, 38.5)), (4336, 3152, (50.6, 39.3))):
    for a in ('today', 'reviewed', 'pits from 1'):
        v = np.array(load(name, a)[y - Y - 20:y - Y + 20, x - X - 20:x - X + 20, 1])
        print(x, y, a, 'middle %.1f mean %.1f' % (np.median(v), v.mean()), '| the review:', his)
his = pathlib.Path('G:/strehl-work/qf-review-pitfit/ld/out') / name / 'form1.npy'
if his.exists():
    a, b, r = np.load(his, mmap_mode='r'), load(name, 'pits from 1'), load(name, 'reviewed')
    e = max(abs(a[i:i + 256].astype(np.float32) - b[i:i + 256]).max() for i in range(0, len(a), 256))
    d = np.concatenate([np.abs(a[i:i + 256].astype(np.float32) - b[i:i + 256]).max(2).ravel() for i in range(0, len(a), 256)])
    f = np.concatenate([np.abs(r[i:i + 256].astype(np.float32) - b[i:i + 256]).max(2).ravel() for i in range(0, len(a), 256)])
    print("against the review's copy: most %.4f DN, 99.9 %% within %.4f, middle %.5f; the form from 2 against it: 99.9 %% within %.3f" % (e, np.quantile(d, .999), np.median(d), np.quantile(f, .999)))
    x, y = 4208, 3504
    v = np.array(a[y - Y - 20:y - Y + 20, x - X - 20:x - X + 20, 1]); print('his at', x, y, 'middle %.1f mean %.1f' % (np.median(v), v.mean()))
