"""Why do two counts of the mask's pieces differ? python -B counts.py <folder of a mix>    pieces of the whole mask, and of the same mask seen only in the three windows"""
from base import *
m = np.ascontiguousarray(np.rot90(np.load(pathlib.Path(sys.argv[1]) / 'mask.npy', mmap_mode='r'), 1)); on = (m >= 128).astype(np.uint8); see = np.zeros_like(on)
for n in ('scarab-1', 'scarab-2', 'scarab-3'):
    w = arms.place(n, 256); (x, y), (h, wd) = w.where(0, 0), w.shape; see[y:y + h, x:x + wd] = 1
line = cv2.imread(str(HERE.parents[2] / 'finishes/green-scarab-a2/chosen/outline.png'), 0) > 127; many = lambda v: cv2.connectedComponents(v, None, 8)[0] - 1
print(f'whole: {many(on)} pieces, {on[line].mean():.2%} of the animal, touched {(m[line] > 0).mean():.2%}; only what lies in the windows: {many(on & see)} pieces, {(on & see)[line].mean():.2%} of the whole animal, {on[see > 0].mean():.2%} of the windows; the windows are {see[line].mean():.1%} of the animal')
