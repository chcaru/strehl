"""qf-closeupp0: warp sidecars (.warpmap.txt) as a table ownscore.py reads: python -I mapcsv.py <in-focus map>
<ordinary map> <capture or arm dir> <out csv>. Placements as written (reference -> frame), not re-gauged."""
import json
import pathlib
import struct
import sys


def read(p):
    out = []
    for x in open(p, encoding='utf-8'):
        q = x.split()
        if len(q) > 5 and q[0].isdigit() and q[1] == 'placed':
            a, b, c, d = (struct.unpack('>d', bytes.fromhex(v))[0] for v in q[2:6])
            out.append((a - 1, b, c, d))
    return out


if __name__ == '__main__':
    new, old = read(sys.argv[1]), read(sys.argv[2])
    pos = json.loads((pathlib.Path(sys.argv[3]) / 'manifest.json').read_text())['focus_positions']
    assert len(new) == len(old) == len(pos), (len(new), len(old), len(pos))
    with open(sys.argv[4], 'w', newline='\n') as fh:
        fh.write('frame,focus,g,rot,tx,ty,ord_g,ord_rot,ord_tx,ord_ty\n')
        for k, r in enumerate(zip(new, old)):
            fh.write(','.join([str(k), '%.0f' % pos[k]] + ['%.9e' % v for v in r[0] + r[1]]) + '\n')
