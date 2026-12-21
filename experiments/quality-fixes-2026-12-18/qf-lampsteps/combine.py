"""qf-lampsteps: join measure.py outputs of single-group captures (session 2: one folder a group) into one.

    python combine.py OUT.npz IN1.npz IN2.npz ...
"""
import json
import pathlib
import sys

import numpy as np


def main():
    out, ins = sys.argv[1], sys.argv[2:]
    rows, frames, arrays = [], [], {}
    meta0 = None
    for p in ins:
        z = np.load(p)
        m = json.loads(str(z['meta']))
        meta0 = meta0 or m
        folder = pathlib.Path(m['capture']).name
        for r in m['rows']:
            rows.append({**r, 'name': f'{folder}/{r["name"]}'})
        frames += m['frames']
        for k in z.files:
            if k != 'meta':
                arrays.setdefault(k, []).append(z[k])
    arrays = {k: np.concatenate(v) for k, v in arrays.items()}
    meta = {**meta0, 'capture': 'combined: ' + ', '.join(pathlib.Path(p).stem for p in ins), 'rows': rows,
            'frames': frames}
    np.savez_compressed(out, meta=np.array(json.dumps(meta)), **arrays)
    print(out, len(rows), {k: v.shape for k, v in arrays.items()})


if __name__ == '__main__':
    main()
