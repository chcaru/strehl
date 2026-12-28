"""The largest changes outside the windows, where no shot is kept: 2496,4511; 2368,4507; 3348,5711; 2799,4715 at 9 times, 50 px wide: newer | the new file | newer lifted | new lifted. And the two merges themselves (root
of the light, before any finish), to see which merge drew what."""
from base3 import *
import tifffile
M = [np.rot90(tifffile.memmap(p, mode='r'), 1) for p in ('G:/strehl-work/qf-scarabglints/mixed-final/master.tiff', F / 'green-scarab-CANDIDATE-no-grid/merge/master.tiff')]; t = []; h = 21
for x, y in ((2496, 4511), (2368, 4507), (3348, 5711), (2799, 4715)):
    a, b = (crop(arr(q), x, y, h) for q in (NEWER, BOTH)); m = [np.sqrt(np.maximum(np.array(v[y - h:y + h + 1, x - h:x + h + 1], np.float32), 0)) for v in M]; k = a.reshape(-1, 3).mean(0) / m[0].reshape(-1, 3).mean(0); print((x, y), 'height in the light, newer merge, other merge', *[ff(v)[h - 1:h + 2, h - 1:h + 2].max((0, 1)).round(1).tolist() for v in m]); t.append(tile([a, b, m[0] * k, m[1] * k], f'{x},{y} newer | NEW | the newer merge | the merge without the grid', 9))
sheet('u9', t)
