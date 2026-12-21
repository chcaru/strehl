"""qf-lampsteps, question 3: a scratch copy of a capture with a light step planted in chosen frames.

    python -I plant-capture.py <capture> <out dir> <gain> <frame name> [<frame name> ...]

Every file of the capture is copied to <out dir> (never a link). Each named frame (`frame-000033.ARW.straw`) is
restored by this lane's strehl-raw-archive, its photosites' light over black is multiplied by <gain> (black 512
kept, rounded, pinned at 0 and 16383) in place in the uncompressed ARW's sample bytes, and the file is packed
again with `strehl-raw-archive pack`. The capture's records are rewritten for the new bytes only where they name
a planted file: the SHA-256 in events.jsonl's file lists, and in transfer-receipts.jsonl the SHA-256, the stored
size and a save time after the new file's. Nothing else changes, so the engine groups, trusts and renders the copy
as it does the capture.

The sample bytes are found by matching LibRaw's whole raw buffer (`raw_image`, 16-bit little-endian, row-major)
against the file: the copy is refused unless exactly one match of the full buffer exists, and the written file
must decode (rawpy) to the planted buffer exactly.
"""
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

import numpy as np
import rawpy

ARCHIVE = 'C:/strehl-scratch/impl/wt/qf-lampsteps/target/release/strehl-raw-archive.exe'
TMP = 'C:/strehl-scratch/impl/qf-lampsteps/tmp'
BLACK = 512


def sha(b):
    return hashlib.sha256(b).hexdigest()


def plant(straw, out_straw, gain):
    tmp = pathlib.Path(tempfile.mkdtemp(prefix='p-', dir=TMP))
    try:
        subprocess.run([ARCHIVE, 'restore', str(straw), '--output-dir', str(tmp)], check=True, capture_output=True)
        arw = tmp / straw.name[:-len('.straw')]
        data = bytearray(arw.read_bytes())
        with rawpy.imread(str(arw)) as raw:
            full = raw.raw_image.copy()
        buf = full.astype('<u2').tobytes()
        whole = bytes(data)
        at = whole.find(buf)
        assert at >= 0, 'raw buffer not found whole'
        assert whole.find(buf, at + 1) < 0, 'raw buffer found twice'
        v = full.astype(np.float64)
        new = np.clip(np.rint((v - BLACK) * gain + BLACK), 0, 16383).astype('<u2')
        new[full <= BLACK] = full[full <= BLACK]  # at or under black: unchanged (no light to scale)
        data[at:at + len(buf)] = new.tobytes()
        arw.write_bytes(bytes(data))
        with rawpy.imread(str(arw)) as raw:
            check = raw.raw_image.copy()
        assert np.array_equal(check, new), 'planted file does not decode to the planted buffer'
        digest = sha(bytes(data))
        if out_straw.exists():
            out_straw.unlink()
        subprocess.run([ARCHIVE, 'pack', str(arw), str(out_straw)], check=True, capture_output=True)
        return digest, len(data)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    cap, out, gain = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), float(sys.argv[3])
    names = set(sys.argv[4:])
    pathlib.Path(TMP).mkdir(parents=True, exist_ok=True)
    assert not out.exists(), 'out dir exists'
    out.mkdir(parents=True)
    for p in sorted(cap.iterdir()):
        if p.is_file():
            shutil.copyfile(p, out / p.name)
    new = {}
    for n in sorted(names):
        digest, size = plant(cap / n, out / n, gain)
        logical = n[:-len('.straw')]
        new[logical] = (digest, size, (out / n).stat().st_size)
        print('planted', n, gain, digest[:16], flush=True)
    lines = []
    for line in open(out / 'events.jsonl', encoding='utf-8'):
        e = json.loads(line)
        files = (((e.get('data') or {}).get('response') or {}).get('files')) or []
        for f in files:
            if f.get('name') in new:
                f['sha256'] = new[f['name']][0]
        lines.append(json.dumps(e, separators=(',', ':')))
    (out / 'events.jsonl').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    rec = []
    for line in open(out / 'transfer-receipts.jsonl', encoding='utf-8'):
        r = json.loads(line)
        if r.get('logical_name') in new:
            d, size, stored = new[r['logical_name']]
            mtime = (out / (r['logical_name'] + '.straw')).stat().st_mtime_ns // 1_000_000
            r.update({'sha256': d, 'bytes': size, 'storage_bytes': stored, 'saved_unix_ms': mtime + 1000})
        rec.append(json.dumps(r, separators=(',', ':')))
    (out / 'transfer-receipts.jsonl').write_text('\n'.join(rec) + '\n', encoding='utf-8')
    print('done', len(new), 'planted of', len(list(out.iterdir())), 'files', flush=True)


if __name__ == '__main__':
    os.environ.setdefault('PYTHONHASHSEED', '0')
    main()
