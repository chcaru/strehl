"""h6.py: every px that the older mask held and today's does not: was it cut at black alone, or toned by the one row that says so and by no other?"""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import hashlib, json, pathlib
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/tb-near3-read/scripts')
import numpy as np, bench
T = sys.modules['bench.through']
for name, master, was in (('beetle', 'G:/strehl-work/qf-pitcard/whole/beetle-unset/master.tiff', 'G:/strehl-work/qf-mends2/store/through/black-jewel-beetle-b-deep-2880e8cc6074-de78cbee'),
                          ('scarab', 'G:/strehl-work/qf-scarabglints/mixed-final/master.tiff', 'G:/strehl-work/tb-near3/store/through/green-scarab-a2-af04061c57ee-8ccb7fcf3872d7')):
    mine = pathlib.Path('G:/strehl-work/tb-review-near2/store-new/through') / pathlib.Path(was).name; was = pathlib.Path(was)
    print(name, 'files there', [f.name for f in was.iterdir() if f.name in ('drawn.npy', 'held.npy')])
    S = bench.stack(master); up = np.rot90(T.ph.opened(S.master), S.turn); now = np.load(mine / json.loads((mine / 'told.json').read_text())['light'], mmap_mode='r')
    held, by, toned = (np.load(mine / n, mmap_mode='r') for n in ('held.npy', 'held-by.npy', 'toned.npy'))
    if (was / 'held.npy').is_file(): print('  held.npy the same as that lane\'s:', bool(np.array_equal(held, np.load(was / 'held.npy', mmap_mode='r'))))
    drawn = np.load(was / 'drawn.npy', mmap_mode='r')
    n = dict(older=0, today=0, let_go=0, cut_alone=0, no_row_for_the_place=0, neither=0, new_ones=0, a_colour_above_black_changed=0)
    for y in range(0, len(up), 256):
        a, b = np.asarray(up[y:y + 256], np.float32), np.asarray(now[y:y + 256], np.float32); d, h = np.asarray(drawn[y:y + 256]) > 0, np.asarray(held[y:y + 256])
        ch = np.abs(a - b) > T.SAME * np.abs(a) + 1e-7; cut = ~(ch & ~((a < 0) & (b == 0))).any(-1); free = np.asarray(by[y:y + 256]) == 0; go = d & ~h
        for k_, v in (('older', d), ('today', h), ('let_go', go), ('cut_alone', go & cut), ('no_row_for_the_place', go & ~cut & free), ('neither', go & ~cut & ~free), ('new_ones', h & ~d), ('a_colour_above_black_changed', go & cut & (ch & (a > 0)).any(-1))): n[k_] += int(v.sum())
    print('  ', n, flush=True)
