"""The finish's quarter-size fields of the beetle, for one merge. CURE=base|new python fields.py : data/beetle-CURE/fields.npz"""
from common import *
sys.path.insert(0, str(Z / 'code/beetle')); import deep, grade
p = deep.p; F = grade.wide(p); D = grade.W; F['cut'] = np.load(D + 'cut-deep.npy', mmap_mode='r'); F['alpha'] = np.load(D + 'alpha-deep.npy', mmap_mode='r'); F['same'] = np.load(D + 'alpha-same.npy', mmap_mode='r'); p['fields'](F)
np.savez(D + 'fields.npz', **{k: np.asarray(v) for k, v in F.items() if getattr(v, 'shape', (0,))[0] == H // 4})
