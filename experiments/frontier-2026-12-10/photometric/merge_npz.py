"""Join flux.py outputs of a stack captured in chunks (tonight's dense stacks: three capture folders a tag).

  python merge_npz.py <out.npz> <chunk1.npz> <chunk2.npz> [...]

Groups are ordered by commanded focus position (`target`), then time; planes are renumbered 1..N in that
order. Nothing else changes, so series.py reads the result as one stack (the chained estimators compare
consecutive planes, which are consecutive positions also across a chunk boundary).
"""
import json
import sys

import numpy as np


def main():
    out, parts = sys.argv[1], sys.argv[2:]
    B, R, C, J = [], [], [], []
    for p in parts:
        z = np.load(p)
        j = json.loads(str(z['journal']))
        B.append(z['blocks'])
        R.append(z['rows'])
        C.append(z['clip'].astype(np.float32))
        for e in j:
            e['chunk'] = p
        J += j
    B, R, C = np.concatenate(B), np.concatenate(R), np.concatenate(C)
    order = sorted(range(len(J)), key=lambda i: (J[i]['target'], J[i]['at']))
    targets = sorted(set(J[i]['target'] for i in order))
    for i in order:
        J[i]['plane'] = targets.index(J[i]['target']) + 1
    np.savez_compressed(out, blocks=B[order], rows=R[order], clip=C[order], journal=json.dumps([J[i] for i in order]))
    print('wrote', out, len(order), 'groups', len(targets), 'positions', targets[0], '..', targets[-1])


if __name__ == '__main__':
    main()
