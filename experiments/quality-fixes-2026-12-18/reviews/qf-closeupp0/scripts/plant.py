"""qf-review-closeupp0: plant a known placement track on a single-shot arm's real frames, as RAW files the engine reads.

    python -I plant.py <arm dir> <base tracks.csv> <target.json> <out arm dir>

The arm's frame k sits at P_k (reference -> frame, half-resolution plane px about the plane's centre), measured by the
engine and read from <base tracks.csv> (columns frame,g,rot,tx,ty). The target T_k is wanted. The new frame is
out(p) = in(P_k(Z(T_k^-1(p)))), Z one zoom for the whole stack so that no pixel is asked from outside a frame; a zoom of
the whole stack is a change of the scene, not of the placements, so the planted truth is T_k itself (relative to the
reference plane, where both are the identity).
<target.json>: {"reference": r, "g": [...], "rot": [...], "tx": [...], "ty": [...]}.

Each of the four colour planes is resampled on its own (Lanczos over 8 x 8 taps, cv2.INTER_LANCZOS4) with its own site
offset. Noise and detail are both resampled, so every plane, the reference too, passes through the same operator.
The strip of the uncompressed ARW is replaced in place; the file is archived with the repository's own archive tool.
Decoding is checked on every file: the strip read here equals rawpy's raw_image, copied inside its context.
"""
import concurrent.futures as cf
import hashlib
import json
import os
import pathlib
import shutil
import struct
import subprocess
import sys

import cv2
import numpy as np
import rawpy

TOOL = r'C:\strehl-scratch\impl\qf-review-closeupp0\bin\strehl-raw-archive.exe'
X0, Y0, W, H = 32, 20, 9504, 6336           # active area of the A7CR frame (rawpy's crop rectangle)
PW, PH = W // 2, H // 2


def strip(buf):
    def ifd(o):
        n = struct.unpack_from('<H', buf, o)[0]
        return {t: (ty, c, v) for t, ty, c, v in (struct.unpack_from('<HHII', buf, o + 2 + 12 * i) for i in range(n))}
    d = ifd(ifd(struct.unpack_from('<I', buf, 4)[0])[330][2])
    w, h = d[256][2] & 0xffff, d[257][2] & 0xffff
    assert d[259][2] & 0xffff == 1 and d[279][2] == w * h * 2, 'not one plain strip'
    return d[273][2], w, h


def affine(g, rot, tx, ty):
    """2x3 matrix of p -> (1 + g + i rot) p + t, about the plane's centre. The engine's a is 1 + g + i rot."""
    return np.array([[1 + g, -rot, tx], [rot, 1 + g, ty], [0, 0, 1.0]])


def one(args):
    k, src, out, base, target, zoom = args
    tmp = out / ('tmp-%d' % k)
    tmp.mkdir()
    name = src.name[:-6]                    # frame-NNNNNN.ARW
    subprocess.run([TOOL, 'restore', str(src), '--output-dir', str(tmp)], check=True, capture_output=True)
    buf = bytearray((tmp / name).read_bytes())
    off, w, h = strip(buf)
    raw = np.frombuffer(buf, '<u2', w * h, off).reshape(h, w).copy()
    with rawpy.imread(str(tmp / name)) as r:
        assert np.array_equal(r.raw_image[:h, :w].copy(), raw), 'decode differs from rawpy'
    A = affine(*base) @ np.diag([zoom, zoom, 1.0]) @ np.linalg.inv(affine(*target))
    act = raw[Y0:Y0 + H, X0:X0 + W].astype(np.float32)
    new = act.copy()
    for sy in (0, 1):
        for sx in (0, 1):
            # sample (i, j) of this site lies at plane coordinate p = (j + sx/2 - 0.25 - PW/2, ...): the engine's
            # convention (Similarity::apply_at about width * 0.5), the two greens' mean lying at the cell's centre
            cx, cy = PW / 2 + 0.25 - sx / 2, PH / 2 + 0.25 - sy / 2
            C = np.array([[1, 0, -cx], [0, 1, -cy], [0, 0, 1.0]])
            M = np.linalg.inv(C) @ A @ C
            new[sy::2, sx::2] = cv2.warpAffine(act[sy::2, sx::2], M[:2], (PW, PH),
                                               flags=cv2.INTER_LANCZOS4 | cv2.WARP_INVERSE_MAP,
                                               borderMode=cv2.BORDER_REFLECT_101)
    # how far outside the frame the corners are asked for (0 = never)
    c = A @ np.array([[-PW / 2, PW / 2, -PW / 2, PW / 2], [-PH / 2, -PH / 2, PH / 2, PH / 2], [1, 1, 1, 1.0]])
    outside = max(0.0, float(np.abs(c[0]).max() - PW / 2), float(np.abs(c[1]).max() - PH / 2))
    raw[Y0:Y0 + H, X0:X0 + W] = np.clip(np.rint(new), 0, 16383).astype(np.uint16)
    buf[off:off + w * h * 2] = raw.astype('<u2').tobytes()
    (tmp / name).write_bytes(buf)
    sha, size = hashlib.sha256(buf).hexdigest(), len(buf)
    subprocess.run([TOOL, 'pack', str(tmp / name), str(out / src.name)], check=True, capture_output=True)
    shutil.rmtree(tmp)
    return k, name, sha, size, outside


def main(arm, tracks, target, out):
    arm, out = pathlib.Path(arm), pathlib.Path(out)
    assert str(out).lower().startswith('c:\\strehl-scratch\\impl\\qf-review-closeupp0\\arms\\'), out
    t = json.loads(pathlib.Path(target).read_text())
    base = np.genfromtxt(tracks, delimiter=',', names=True)
    files = sorted(arm.glob('frame-*.ARW.straw'))
    n = len(files)
    assert n == len(base) == len(t['g']), (n, len(base), len(t['g']))
    P = [tuple(base[c][k] for c in ('g', 'rot', 'tx', 'ty')) for k in range(n)]
    T = [(t['g'][k], t['rot'][k], t['tx'][k], t['ty'][k]) for k in range(n)]
    # the largest zoom that keeps every corner of every new frame inside its source frame
    zoom = 1.0
    for _ in range(60):
        worst = 0.0
        for p, q in zip(P, T):
            A = affine(*p) @ np.diag([zoom, zoom, 1.0]) @ np.linalg.inv(affine(*q))
            c = A @ np.array([[-PW / 2, PW / 2, -PW / 2, PW / 2], [-PH / 2, -PH / 2, PH / 2, PH / 2], [1, 1, 1, 1.0]])
            worst = max(worst, np.abs(c[0]).max() / (PW / 2), np.abs(c[1]).max() / (PH / 2))
        if worst <= 1.0:
            break
        zoom *= 0.9999 / worst
    print('PLANT %d frames, one zoom %.5f, worst reach %.5f of the half frame' % (n, zoom, worst), flush=True)
    out.mkdir(parents=True, exist_ok=False)
    cv2.setNumThreads(2)
    got = {}
    with cf.ProcessPoolExecutor(int(os.environ.get('PLANT_WORKERS', '6'))) as ex:
        for k, name, sha, size, outside in ex.map(one, [(k, files[k], out, P[k], T[k], zoom) for k in range(n)]):
            assert outside < 0.01, (k, outside)
            got[name] = (sha, size)
    ev = [json.loads(x) for x in open(arm / 'events.jsonl', encoding='utf-8')]

    def fix(x):
        if isinstance(x, dict):
            if x.get('name') in got and 'sha256' in x:
                x['sha256'], x['bytes'] = got[x['name']]
            for v in x.values():
                fix(v)
        elif isinstance(x, list):
            for v in x:
                fix(v)
    fix(ev)
    with open(out / 'events.jsonl', 'w', encoding='utf-8', newline='\n') as fh:
        fh.writelines(json.dumps(e) + '\n' for e in ev)
    with open(out / 'transfer-receipts.jsonl', 'w', encoding='utf-8', newline='\n') as fh:
        for name in sorted(got):
            fh.write(json.dumps({'durable': True, 'ok': True, 'logical_name': name, 'sha256': got[name][0]}) + '\n')
    shutil.copyfile(arm / 'manifest.json', out / 'manifest.json')
    (out.parent / (out.name + '.plant.json')).write_text(json.dumps(dict(arm=str(arm), tracks=str(tracks), zoom=zoom,
                                                                         target=t, sha256={k: v[0] for k, v in got.items()})))
    print('PLANT done', out, flush=True)


if __name__ == '__main__':
    main(*sys.argv[1:])
