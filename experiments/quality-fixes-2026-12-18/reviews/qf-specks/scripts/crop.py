"""qf-review-specks: more pairs from two full-size exports.   python -I crop.py <off avif> <on avif> <out dir> <name,x,y,size> ..."""
import sys
sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import eye
A, B = eye.nits(sys.argv[1]), eye.nits(sys.argv[2])
for a in sys.argv[4:]:
    n, x, y, s = a.split(',')
    eye.pair(A, B, int(x), int(y), int(s), sys.argv[3] + '/' + n + '-x%d-y%d-' + s + '.png')
