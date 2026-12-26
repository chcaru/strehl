"""Is `unset` the chosen master, and if not, how far off?   python -B equal.py harsh|crossed"""
from lib import *
c = sys.argv[1]; old = np.rot90(tifffile.memmap(CHOSEN[c] / 'master.tiff', mode='r')); d = json.loads((where(c, 'unset') / 'run.json').read_text()); print(c, 'equals_chosen by hash:', d['equals_chosen'], d['master_sha256'][:12], 'chosen', d['chosen_master_sha256'][:12])
n = ne = 0; top = 0.; hist = np.zeros(4, 'i8')
for y in range(0, H, 528):
    a, b = np.asarray(old[y:y + 528], 'f4') * DN, part(c, 'unset', y, y + 528); e = np.abs(a - b).max(-1); n += e.size; ne += (e > 0).sum(); top = max(top, e.max()); hist += [(e > t).sum() for t in (.1, 1, 10, 100)]
print('  px that differ %d of %d; over 0.1, 1, 10, 100 DN: %s; the most %.2f DN' % (ne, n, hist.tolist(), top))
