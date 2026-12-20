"""Review qf-smallfixes, Q63: make the planted copy of the scratch subset capture.

    python -I plant.py <subset folder> <planted folder> <raw folder> <archive tool>

Copies the subset (already in this scratch) to <planted folder>, then for plane 3's highlight group (frames 17 to 20)
writes planted ARWs into <raw folder>/planted: a 32 x 32 photosite block at (7584, 1064), the only fully clipped
region of the plane's base member 1, set to 16383 (the top code) in member 2 only and to 0.85 of the range above
black in members 1, 3 and 4 (under the pin, under LIFT_OWN). Each is packed with the archive tool, replaces its
archive in the planted copy, and its SHA-256 is rewritten in the copy's events.jsonl and transfer-receipts.jsonl.
"""
import hashlib
import json
import pathlib
import shutil
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
X, Y, W, H = 7584, 1064, 32, 32
BLACK = 512
UNDER = int(round(BLACK + 0.85 * (16383 - BLACK)))
VALUES = {'frame-000017.ARW': UNDER, 'frame-000018.ARW': 16383, 'frame-000019.ARW': UNDER,
          'frame-000020.ARW': UNDER}


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 24), b''):
            h.update(c)
    return h.hexdigest()


def main():
    sub, out, raw, tool = (pathlib.Path(a) for a in sys.argv[1:5])
    for p in (out, raw):
        assert str(p.resolve()).lower().startswith(str(HERE).lower()), p
    assert not out.exists()
    shutil.copytree(sub, out)
    planted = raw / 'planted'
    planted.mkdir(exist_ok=True)
    new = {}
    for name, value in VALUES.items():
        dst = planted / name
        if dst.exists():
            dst.unlink()
        r = subprocess.run([sys.executable, '-I', str(HERE / 'arw.py'), 'plant', str(raw / name), str(dst),
                            str(X), str(Y), str(W), str(H), str(value)], capture_output=True, text=True)
        print(name, r.stdout.strip(), r.stderr.strip())
        assert r.returncode == 0
        straw = out / (name + '.straw')
        straw.unlink()
        r = subprocess.run([str(tool), 'pack', str(dst), str(straw)], capture_output=True, text=True)
        print(' pack', r.returncode, r.stdout.strip()[-160:], r.stderr.strip()[-300:])
        assert r.returncode == 0
        new[name] = sha(dst)
    lines = []
    for line in open(out / 'events.jsonl', encoding='utf-8'):
        e = json.loads(line)
        if e['event'] in ('capture_buffered', 'capture_complete'):
            changed = False
            for f in e['data']['response'].get('files') or []:
                if f.get('name') in new:
                    f['sha256'] = new[f['name']]
                    changed = True
            if changed:
                line = json.dumps(e) + '\n'
        lines.append(line)
    (out / 'events.jsonl').write_text(''.join(lines), encoding='utf-8')
    rec = []
    for line in open(out / 'transfer-receipts.jsonl', encoding='utf-8'):
        r = json.loads(line)
        if r.get('logical_name') in new:
            r['sha256'] = new[r['logical_name']]
            r['bytes'] = (planted / r['logical_name']).stat().st_size
            r['storage_bytes'] = (out / (r['logical_name'] + '.straw')).stat().st_size
            line = json.dumps(r) + '\n'
        rec.append(line)
    (out / 'transfer-receipts.jsonl').write_text(''.join(rec), encoding='utf-8')
    print('planted', new)


if __name__ == '__main__':
    main()
