"""Whole-window folds, for the places near a cut edge: 'all-<arm>.npy'. Near a cut the light from beyond it is missing, in every arm alike.
    python -B mine.py wholes <subject> <arm> ..."""
from common import *
from folds import folder, inner, slug
name, *arms = sys.argv[1:]
w = inner(name, 0)
owed = [a for a in arms if not (folder(name) / ('all-' + slug(a) + '.npy')).exists()]
if owed:
    with contextlib.nullcontext() if os.environ.get('SLOT_IS_HELD') else held('the whole window, ' + name):
        for a in owed:
            np.save(folder(name) / ('all-' + slug(a) + '.npy'), bench.fold(w, ARMS[a], on='card', filled_by=w.build).light)
            print(name, a, 'folded', flush=True)
x, y = w.where(0, 0)
print(name, 'lies at', x, y, '; the judging script has it at', corner(opened(name).wide))
