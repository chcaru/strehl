"""Review of qf-lightwarn (the lane's plant-small.py with one more kind of plant, `colour`, and this review's
places): a small scratch copy of a few planes of a capture, with a light change planted.

    python -I plant-rv.py <archive.exe> <capture> <out dir> <first plane> <planes> <members> <spec>

<members> is `1` (member 1 of each group planted: what the light reading reads) or `all` (every member: what a
lamp does; the four-shot gate then sees no change inside a group). <spec>:

    steady             nothing planted (the copy alone)
    step:P:G           every plane from P on multiplied by G (a step of G between planes P-1 and P)
    drift:R            plane p multiplied by R ** (p - first)  (a drift of R a plane)
    flash:S            plane p multiplied by a gain drawn from 1 + S * N(0, 1), seed 1 (a flash's scatter)
    drift:R:A:B        a drift from plane A to plane B only (held after B)
    colour:P:R:G:B     every plane from P on, red, green and blue sites multiplied by R, G and B
    member:P:I:G       member I of plane P's groups multiplied by G as well (a change inside one group)

Specs joined by `+` multiply (`drift:1.009:40:48+step:52:0.9+member:56:2:0.8`).

The route is qf-lampsteps' plant-capture.py (restore the .straw with strehl-raw-archive, scale the light over black
in the ARW's sample bytes, black 512 and clip 16383 kept, pack again, check that rawpy decodes the planted buffer
exactly), on a copy of only the chosen planes' files: events.jsonl keeps the capture events' files of those planes,
transfer-receipts.jsonl their receipts (new hashes, sizes and times for planted files). The capture is only read;
every file of the copy is a copy, never a link.
"""
import hashlib
import json
import pathlib
import random
import shutil
import subprocess
import sys
import tempfile

import numpy as np
import rawpy

BLACK = 512
TMP = 'C:/strehl-scratch/impl/qf-review-lightwarn/tmp'

COLOUR = {}


def sha(b):
    return hashlib.sha256(b).hexdigest()


def plant(archive, straw, out_straw, gain):
    tmp = pathlib.Path(tempfile.mkdtemp(prefix='p-', dir=TMP))
    try:
        subprocess.run([archive, 'restore', str(straw), '--output-dir', str(tmp)], check=True, capture_output=True)
        arw = tmp / straw.name[:-len('.straw')]
        data = bytearray(arw.read_bytes())
        with rawpy.imread(str(arw)) as raw:
            full, colours = raw.raw_image.copy(), raw.raw_colors.copy()
        if isinstance(gain, tuple):
            gain = np.asarray([gain[0], gain[1], gain[2], gain[1]])[colours]
        buf = full.astype('<u2').tobytes()
        whole = bytes(data)
        at = whole.find(buf)
        assert at >= 0, 'raw buffer not found whole'
        assert whole.find(buf, at + 1) < 0, 'raw buffer found twice'
        v = full.astype(np.float64)
        new = np.clip(np.rint((v - BLACK) * gain + BLACK), 0, 16383).astype('<u2')
        new[full <= BLACK] = full[full <= BLACK]
        data[at:at + len(buf)] = new.tobytes()
        arw.write_bytes(bytes(data))
        with rawpy.imread(str(arw)) as raw:
            check = raw.raw_image.copy()
        assert np.array_equal(check, new), 'planted file does not decode to the planted buffer'
        if out_straw.exists():
            out_straw.unlink()
        subprocess.run([archive, 'pack', str(arw), str(out_straw)], check=True, capture_output=True)
        return sha(bytes(data)), len(data)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def gains(spec, first, planes):
    """Per plane, the product of the specs joined by `+`; and per (plane, member index), extra member gains."""
    ps = range(first, first + planes)
    g = {p: 1.0 for p in ps}
    member = {}
    for part in spec.split('+'):
        kind, *rest = part.split(':')
        if kind == 'steady':
            continue
        if kind == 'step':
            at, s = int(rest[0]), float(rest[1])
            for p in ps:
                g[p] *= s if p >= at else 1.0
        elif kind == 'drift':
            # drift:R, or drift:R:FROM:TO (held at its last value after TO)
            r = float(rest[0])
            lo, hi = (int(rest[1]), int(rest[2])) if len(rest) == 3 else (first, first + planes - 1)
            for p in ps:
                g[p] *= r ** (min(max(p, lo), hi) - lo)
        elif kind == 'flash':
            s, rnd = float(rest[0]), random.Random(1)
            for p in ps:
                g[p] *= 1.0 + s * rnd.gauss(0.0, 1.0)
        elif kind == 'colour':
            COLOUR.update({p: tuple(float(x) for x in rest[1:]) for p in ps if p >= int(rest[0])})
        elif kind == 'member':
            # member:P:I:G, member I (from 1) of plane P's groups, on top of the plane's gain
            member[(int(rest[0]), int(rest[1]))] = float(rest[2])
        else:
            raise SystemExit('unknown spec %s' % part)
    return g, member


def main():
    archive, cap, out = sys.argv[1], pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
    first, planes, members, spec = int(sys.argv[4]), int(sys.argv[5]), sys.argv[6], sys.argv[7]
    g, member_gain = gains(spec, first, planes)
    index_of = {}
    pathlib.Path(TMP).mkdir(parents=True, exist_ok=True)
    assert not out.exists(), 'out dir exists'
    out.mkdir(parents=True)
    keep, member1, lines = set(), set(), []
    plane_of = {}
    for line in open(cap / 'events.jsonl', encoding='utf-8'):
        e = json.loads(line)
        files = (((e.get('data') or {}).get('response') or {}).get('files'))
        if e.get('event') in ('capture_buffered', 'capture_complete') and isinstance(files, list):
            kept = [f for f in files if f.get('plane') in g]
            if not kept:
                continue
            e['data']['response']['files'] = kept
            for f in kept:
                keep.add(f['name'])
                plane_of[f['name']] = f['plane']
                index_of[f['name']] = f.get('member_index', 1)
                if f.get('member_index', 1) == 1:
                    member1.add(f['name'])
        lines.append(e)
    new = {}
    for name in sorted(keep):
        src = cap / (name + '.straw')
        if not src.is_file():
            src = cap / name
        gain = g[plane_of[name]] if (members == 'all' or name in member1) else 1.0
        gain *= member_gain.get((plane_of[name], index_of[name]), 1.0)
        if plane_of[name] in COLOUR and (members == 'all' or name in member1):
            gain = tuple(gain * x for x in COLOUR[plane_of[name]])
        planted = gain != 1.0
        if planted:
            assert src.name.endswith('.straw'), 'only archived frames are planted'
            d, size = plant(archive, src, out / src.name, gain)
            new[name] = (d, size, (out / src.name).stat().st_size)
        else:
            shutil.copyfile(src, out / src.name)
    for e in lines:
        for f in (((e.get('data') or {}).get('response') or {}).get('files')) or []:
            if f.get('name') in new:
                f['sha256'] = new[f['name']][0]
    (out / 'events.jsonl').write_text(''.join(json.dumps(e, separators=(',', ':')) + '\n' for e in lines),
                                      encoding='utf-8')
    rec = []
    for line in open(cap / 'transfer-receipts.jsonl', encoding='utf-8'):
        r = json.loads(line)
        if r.get('logical_name') not in keep:
            continue
        if r['logical_name'] in new:
            d, size, stored = new[r['logical_name']]
            mtime = (out / (r['logical_name'] + '.straw')).stat().st_mtime_ns // 1_000_000
            r.update({'sha256': d, 'bytes': size, 'storage_bytes': stored, 'saved_unix_ms': mtime + 1000})
        rec.append(json.dumps(r, separators=(',', ':')))
    (out / 'transfer-receipts.jsonl').write_text('\n'.join(rec) + '\n', encoding='utf-8')
    if (cap / 'result.json').is_file():  # the capture ended: the checker finishes on it
        shutil.copyfile(cap / 'result.json', out / 'result.json')
    (out / 'planted.json').write_text(json.dumps({'source': str(cap), 'first': first, 'planes': planes,
                                                  'members': members, 'spec': spec, 'gains': g,
                                                  'member_gains': {'%d:%d' % k: v for k, v in member_gain.items()},
                                                  'planted_files': sorted(new)}, indent=1), encoding='utf-8')
    print('copied', len(keep), 'files, planted', len(new), flush=True)


if __name__ == '__main__':
    main()
