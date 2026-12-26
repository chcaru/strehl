"""The kept window of the green scarab with its planes joined with the mend; and the check of the planes joined again.
    python -B window.py check <off|long|colour>   each joined plane against the kept window's own
    python -B window.py make <long|colour>        a window of the mended planes, beside the kept one's form
What a fill measures over whole frames is taken from the kept window: each plane's noise share by size (`beta`) and the merge's thresholds."""
import hashlib
import json
import pathlib
import sys

import numpy as np

WINDOW = pathlib.Path('G:/strehl-work/qf-pitfit/judge/store/scarab')
OUT = pathlib.Path('G:/strehl-work/qf-joinblack/rejoined')
MADE = {'long': 'scarab-long', 'colour': 'scarab-colour'}
head = json.loads((WINDOW / 'window.json').read_bytes())
_, _, W, H = head['rect']
N = W * H
sha = lambda b: hashlib.sha256(b).hexdigest()


def unpack(b, listed):
    if listed > N:
        return np.frombuffer(b, '<f4').copy()
    out = np.frombuffer(b, '<u2', N).astype('<f4')
    out[np.frombuffer(b, '<u4', listed, 2 * N)] = np.frombuffer(b, '<f4', listed, 2 * N + 4 * listed)
    return out


def pack(v):
    """As the engine packs a plane (window.rs `pack`)."""
    whole = np.clip(np.trunc(v), 0, 65535).astype('<u2')
    odd = np.flatnonzero(whole.astype('<f4').view('<u4') != v.view('<u4')).astype('<u4')
    if len(odd) * 4 > N:
        return N + 1, v.astype('<f4').tobytes()
    return len(odd), whole.tobytes() + odd.tobytes() + v[odd].astype('<f4').tobytes()


def kept(frame, f):
    out = []
    for at, listed, _ in frame['blocks']:
        f.seek(at)
        out.append(f.read(4 * N if listed > N else 2 * N + 8 * listed))
    return out


def joined(arm, q):
    return np.fromfile(OUT / arm / ('joined-%d.f32' % q), '<f4').reshape(13, N)


def check(arm):
    same = planes = 0
    changed, far, most = [], 0, 0
    with open(WINDOW / 'planes.bin', 'rb') as f:
        for frame in head['frames']:
            q = frame['plane']
            if not (OUT / arm / ('joined-%d.f32' % q)).exists():
                continue
            planes += 1
            new, blocks = joined(arm, q), kept(frame, f)
            if arm == 'off':
                mine = [pack(v) for v in new]
                ok = [m[0] == b[1] and sha(m[1]) == b[2] for m, b in zip(mine, frame['blocks'])]
                same += all(ok)
                print('plane %3d: %d of 13 blocks the kept window\'s own, by their hashes; first %s' % (q, sum(ok), frame['blocks'][0][2][:16]))
                if not all(ok):
                    old = np.stack([unpack(b, k[1]) for b, k in zip(blocks, frame['blocks'])])
                    d = old != new
                    print('   differ:', d.sum(1).tolist(), 'most %.3f DN' % abs(old - new)[:12].max())
            else:
                old = np.stack([unpack(b, k[1]) for b, k in zip(blocks, frame['blocks'])])
                d = (old != new)[:12]
                changed.append(d.mean())
                # A value may change only within the reach of a bright sample; one round it that lies 24 px from any above 6,000 DN is far.
                from scipy import ndimage
                bright = ndimage.binary_dilation((old[:12].max(0) > 6000).reshape(H, W), np.ones((3, 3)), 12)
                far += d.reshape(12, H, W)[:, ~bright].sum()
    if arm == 'off':
        print('%d planes joined again, %d of them the kept window\'s own bytes' % (planes, same))
    else:
        print('%d planes: %.3f %% of their values changed by the mend (least %.3f, most %.3f); changed further than 24 px from light above 6,000 DN: %d' % (
            planes, 100 * np.mean(changed), 100 * min(changed), 100 * max(changed), far))


def make(arm):
    made = pathlib.Path('G:/strehl-work/qf-joinblack/judge/store') / MADE[arm]
    made.mkdir(parents=True, exist_ok=True)
    at, frames = 0, []
    with open(made / 'planes.bin', 'wb') as out:
        for frame in head['frames']:
            blocks = []
            for v in joined(arm, frame['plane']):
                listed, b = pack(v)
                out.write(b)
                blocks.append([at, listed, sha(b)])
                at += len(b)
            frames.append(frame | {'blocks': blocks})
    new = head | {'frames': frames, 'switches': head['switches'] | {'STREHL_HIGHLIGHT_EDGE': arm}}
    new['key'] = sha((head['key'] + ' planes joined again, STREHL_HIGHLIGHT_EDGE=' + arm).encode())
    (made / 'whole.f32').write_bytes((WINDOW / 'whole.f32').read_bytes())
    text = json.dumps(new).encode()
    (made / 'window.json').write_bytes(text)
    (made / 'window.sha256').write_text(sha(text))
    print('made', at / 1e9, 'GB')


check(sys.argv[2]) if sys.argv[1] == 'check' else make(sys.argv[2])
