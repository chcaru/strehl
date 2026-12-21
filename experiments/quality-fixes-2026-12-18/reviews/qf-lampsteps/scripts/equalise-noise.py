"""qf-review-lampsteps, the NOISE-MATCHED evenly lit arm (this review's change marked below), from qf-lampsteps' evenly lit arm: a scratch copy of a capture with each frame's light scaled by a gain per CFA
site, the placements and every other file untouched.

    python -I equalise.py <capture> <out dir> <gains.json> [--workers N] [--in-place]

<out dir> must not exist (first pass), or with --in-place must be an earlier copy of the same capture (every
.straw is rewritten from the ORIGINAL capture, and the records are copied from the original again before they
are rewritten, so a second pass never compounds a first).

Per frame (`frame-*.ARW.straw`): restored by this lane's strehl-raw-archive build into scratch; LibRaw's whole
raw buffer (`raw_image`) found exactly once in the uncompressed file; each photosite's signal over black (512,
every site) multiplied by its CFA site's gain from gains.json (`frames[name].gain`, four values, site =
2 * (y % 2) + x % 2 of the active area, the same indexing measure.py used), rounded. Every gain is at most 1,
so nothing is scaled up and no photosite is pushed into clipping.

Clipped photosites: a photosite at or above KEEP = black + 0.95 * (15360 - black) (pixel_shift::CLIP_FRACTION of
the engine's range, the highest clip test the engine applies) keeps its original value, so every clip test the
engine applies (0.75 to 0.95 of the range, and the white level itself) still reads it as clipped. Scaled down,
such a site would read as an unclipped value that the light never produced. Counted per frame: `kept` (at or
over KEEP) and `white` (at or over the engine's white 15360). Sites under black and the masked margins are
scaled the same way (signal over black <= 0 stays <= 0 after a gain <= 1; values under black are left as
they are).

The written file must decode (rawpy) to exactly the intended buffer; it is then packed with
`strehl-raw-archive pack`. events.jsonl and transfer-receipts.jsonl are rewritten only where they name a
rewritten file (its SHA-256, size, stored size and a save time after the new file's), as plant-capture.py does.
With every gain exactly 1 (gains.py --unity) the route rewrites every frame through restore, buffer, pack and the
records, and must reproduce the capture's render: the identity check.
"""
import argparse
import hashlib
import json
import pathlib
import shutil
import subprocess
import tempfile
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import rawpy

ARCHIVE = 'C:/strehl-scratch/impl/wt/qf-lampsteps/target/release/strehl-raw-archive.exe'
TMP = 'C:/strehl-scratch/impl/qf-review-lampsteps/tmp'
BLACK = 512.0
WHITE = 15360.0
KEEP = BLACK + 0.95 * (WHITE - BLACK)
# ISO 100 terms of crates/strehl-core/profiles/ilce-7cr.toml: 0.4 DN per electron, read noise 3.3 e.
A_DN = 0.4
R2_DN = (0.4 * 3.3) ** 2


def one(job):
    src, dst, gain = pathlib.Path(job[0]), pathlib.Path(job[1]), np.asarray(job[2], dtype=np.float64)
    tmp = pathlib.Path(tempfile.mkdtemp(prefix='e-', dir=TMP))
    rng = np.random.default_rng(int(hashlib.sha256(src.name.encode()).hexdigest()[:8], 16))
    try:
        subprocess.run([ARCHIVE, 'restore', str(src), '--output-dir', str(tmp)], check=True, capture_output=True)
        arw = tmp / src.name[:-len('.straw')]
        data = bytearray(arw.read_bytes())
        with rawpy.imread(str(arw)) as raw:
            full = raw.raw_image.copy()
            s = raw.sizes
            oy, ox = s.top_margin + s.crop_top_margin, s.left_margin + s.crop_left_margin
            blk = np.array(raw.black_level_per_channel, dtype=np.float64)
        assert np.all(blk == BLACK), 'black %s' % blk
        buf = full.astype('<u2').tobytes()
        at = data.find(buf)
        assert at >= 0, 'raw buffer not found whole'
        assert data.find(buf, at + 1) < 0, 'raw buffer found twice'
        del buf
        h, w = full.shape
        xx = (np.arange(w) - ox) % 2
        new = np.empty_like(full)
        kept = 0
        # In bands of 256 rows (memory: a worker holds about 0.7 GB, not 2.4 GB as with whole-frame float64).
        for y0 in range(0, h, 256):
            v = full[y0:y0 + 256].astype(np.float64)
            yy = (np.arange(y0, y0 + v.shape[0]) - oy) % 2
            g = gain[2 * yy[:, None] + xx[None, :]]
            # The noise-matched arm: every photosite under KEEP is scaled over black (also under black), then given
            # Gaussian noise of variance A g S (1 - g) + R2 (1 - g^2), S = max(v - black, 0), so its variance is the
            # injected model's at its new level (A S' + R2) rather than g^2 (A S + R2).
            s = np.maximum(v - BLACK, 0.0)
            var = np.maximum(A_DN * g * s * (1.0 - g) + R2_DN * (1.0 - g * g), 0.0)
            nv = np.rint((v - BLACK) * g + BLACK + rng.standard_normal(v.shape) * np.sqrt(var))
            keep = v >= KEEP
            kept += int(keep.sum())
            nv[keep] = v[keep]
            new[y0:y0 + 256] = np.clip(nv, 0, 65535).astype(np.uint16)
        data[at:at + 2 * new.size] = new.astype('<u2').tobytes()
        arw.write_bytes(data)
        with rawpy.imread(str(arw)) as raw:
            assert np.array_equal(raw.raw_image, new), 'written file does not decode to the intended buffer'
        digest = hashlib.sha256(data).hexdigest()
        if dst.exists():
            dst.unlink()
        subprocess.run([ARCHIVE, 'pack', str(arw), str(dst)], check=True, capture_output=True)
        return {'name': src.name, 'sha256': digest, 'bytes': len(data), 'stored': dst.stat().st_size,
                'gain': gain.tolist(), 'kept': kept, 'white': int((full >= WHITE).sum()),
                'changed': int((new != full).sum()), 'mtime_ms': dst.stat().st_mtime_ns // 1_000_000}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('capture')
    ap.add_argument('out')
    ap.add_argument('gains')
    ap.add_argument('--workers', type=int, default=3)
    ap.add_argument('--in-place', action='store_true')
    a = ap.parse_args()
    cap, out = pathlib.Path(a.capture), pathlib.Path(a.out)
    gains = json.load(open(a.gains))['frames']
    pathlib.Path(TMP).mkdir(parents=True, exist_ok=True)
    if a.in_place:
        assert out.is_dir()
    else:
        assert not out.exists(), 'out dir exists'
        out.mkdir(parents=True)
    names = sorted(p.name for p in cap.iterdir() if p.is_file())
    straws = [n for n in names if n.endswith('.straw')]
    for n in names:
        if not n.endswith('.straw'):
            shutil.copyfile(cap / n, out / n)
    missing = [n for n in straws if n not in gains]
    assert not missing, 'no gain for %d frames, e.g. %s' % (len(missing), missing[:3])
    jobs = [(str(cap / n), str(out / n), gains[n]['gain']) for n in straws]
    res = {}
    with ProcessPoolExecutor(a.workers) as ex:
        for k, r in enumerate(ex.map(one, jobs, chunksize=1), 1):
            res[r['name'][:-len('.straw')]] = r
            if k % 16 == 0 or k == len(jobs):
                print('%d/%d %s gain %s kept %d white %d changed %d' % (
                    k, len(jobs), r['name'], ' '.join('%.4f' % x for x in r['gain']), r['kept'], r['white'],
                    r['changed']), flush=True)
    lines = []
    for line in open(cap / 'events.jsonl', encoding='utf-8'):
        e = json.loads(line)
        for f in (((e.get('data') or {}).get('response') or {}).get('files')) or []:
            if f.get('name') in res:
                f['sha256'] = res[f['name']]['sha256']
        lines.append(json.dumps(e, separators=(',', ':')))
    (out / 'events.jsonl').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    rec = []
    for line in open(cap / 'transfer-receipts.jsonl', encoding='utf-8'):
        r = json.loads(line)
        x = res.get(r.get('logical_name'))
        if x:
            r.update({'sha256': x['sha256'], 'bytes': x['bytes'], 'storage_bytes': x['stored'],
                      'saved_unix_ms': x['mtime_ms'] + 1000})
        rec.append(json.dumps(r, separators=(',', ':')))
    (out / 'transfer-receipts.jsonl').write_text('\n'.join(rec) + '\n', encoding='utf-8')
    json.dump(res, open(str(out) + '.equalise.json', 'w'), indent=1)
    print('done', len(res), 'frames rewritten; kept (>= KEEP) total %d, white total %d, changed total %d' % (
        sum(r['kept'] for r in res.values()), sum(r['white'] for r in res.values()),
        sum(r['changed'] for r in res.values())), flush=True)


if __name__ == '__main__':
    main()
