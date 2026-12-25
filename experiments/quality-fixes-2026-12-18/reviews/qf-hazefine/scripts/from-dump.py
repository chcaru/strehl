"""A window that `strehl window` can fold, written from an older dump of the same fold (another lane's, read only).    python -B from-dump.py dfly0 dfly2 weevil0 close0      (disk only)
The dump holds what the engine handed to its fold in a whole render: every placed plane (12 site planes, the luma's variance) and each plane's own noise. It does not hold the
averaging gate's thresholds of the whole picture, so the engine measures them on the window. How far that is from the whole render is measured afterwards (read.py, 'whole').
Under 900 samples a side the engine takes one size of detail fewer than in the whole picture, so a smaller window is made 904 by repeating its last row and column."""
import hashlib
import json
import pathlib
import re
import sys
import numpy as np
OLD, OUT = pathlib.Path('C:/strehl-scratch/impl'), pathlib.Path('G:/strehl-work/qf-review-hazefine/store')
DUMPS = {'dfly0': ('qf-review-haze/b/dump/dfly', 0, (2688, 256, 1408, 1408)), 'dfly2': ('qf-review-haze/b/dump/dfly', 2, (896, 896, 896, 896)),
         'weevil0': ('qf-review-finewinners/dump/weevil', 0, (2432, 1024, 896, 896)), 'close0': ('qf-review-finewinners/dump/close', 0, (896, 2048, 896, 896))}
LIKE = json.load(open('G:/strehl-work/tb3-window/store2/beetle/window.json'))
for tag in sys.argv[1:]:
    src, r, rect = DUMPS[tag]
    src, d = OLD / src, OUT / tag
    d.mkdir(parents=True, exist_ok=True)
    beta, half = {}, {}
    for line in open(src / 'notes.txt'):
        m = re.match(r'frame pass 2 n (\d+) acc (\d) beta \[(.*?)\]', line)
        if m:
            beta[int(m[1])], half[int(m[1])] = [float(v) for v in m[3].split(',')][:4], int(m[2])
    n, px = len(beta), rect[2] * rect[3]
    more = [max(0, 904 - v) for v in rect[2:]]
    wide = lambda p: np.pad(p.reshape(rect[3], rect[2]), ((0, more[1]), (0, more[0])), mode='edge')      # noqa: E731
    assert sorted(beta) == list(range(n)) and all(half[j] == j % 2 for j in half), 'halves do not take turns'
    assert all(v % 128 == 0 for v in rect[:2])
    frames, at = [], 0
    with open(d / 'planes.bin', 'wb') as f:
        for j in range(n):
            v = np.fromfile(src / ('p2-f%03d-r%d.f32' % (j, r)), '<f4')
            assert v.size == 13 * px, (tag, j, v.size)
            blocks = []
            for p in v.reshape(13, px):
                b = wide(p).tobytes()
                blocks.append([at, len(b) // 4 + 1, hashlib.sha256(b).hexdigest()])
                f.write(b)
                at += len(b)
            frames.append(dict(plane=j, chunk=0, beta=beta[j], blocks=blocks))
    whole = b''.join(wide(p).tobytes() for p in np.fromfile(src / ('finish3-r%d.f32' % r), '<f4').reshape(12, px))
    (d / 'whole.f32').write_bytes(whole)
    head = {k: LIKE[k] for k in ('form', 'planes', 'sites', 'black', 'white', 'merge')}
    head |= dict(build='from-dump-' + tag, key='from-dump-' + tag, stack=[], rect=[rect[0], rect[1], rect[2] + more[0], rect[3] + more[1]], grid=[4752, 3168], halves=True, per_chunk=n, switches={}, recipe={}, frames=frames,
                 thresholds=[], whole_sha256=hashlib.sha256(whole).hexdigest())
    (d / 'window.json').write_text(json.dumps(head))
    print(tag, 'planes', n, 'rect', rect, 'GB %.1f' % (at / 1e9), flush=True)
