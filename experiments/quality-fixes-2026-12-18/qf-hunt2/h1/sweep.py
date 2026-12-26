"""If blue alone is moved, does the violet edge change sides?   python -B sweep.py <subject>
The window's sharp shots and its finished merge through one grade (chosen.py), blue moved sideways by so many px (over 0 = to the right) in camera colours."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[1] / 'scripts'))
import mat
from rimtest import *

if __name__ == '__main__':
    mat.guard(1.8)
    s = sys.argv[1]
    M = np.array(mat.MATRIX[s], 'f4').T
    inv = np.linalg.inv(M).astype('f4')
    for name, a in (('merge', mat.finished(s)), ('sharp shots', np.load(OUT / f'{s}-comp.npy', mmap_mode='r'))):
        for d in (-.3, 0, .1, .2, .3, .5):
            R = []
            for y in range(0, a.shape[0] - 860, 800):
                c = (np.array(a[y:y + 860]) @ inv).astype('f4')
                if d:
                    c[..., 2] = cv2.warpAffine(c[..., 2], np.float32([[1, 0, d], [0, 1, 0]]), (c.shape[1], c.shape[0]), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
                R.append(tally(graded(c @ M), slice(30, 830)))
            told('%s %s, blue moved %+.1f' % (s, name, d), np.concatenate(R))
