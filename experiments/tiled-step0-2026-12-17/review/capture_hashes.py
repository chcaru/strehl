"""Review of lane step0-analysis: are the four captures byte-unchanged?

Each capture's journal (`events.jsonl`, `capture_buffered`) records every RAW's SHA-256 as the receiver stored it. This
hashes every `<name>.straw` in the folder and compares. Read only: files are opened for reading, nothing is written
into a capture folder. Four reader threads.

    python -I capture_hashes.py <out.txt> <capture dir> [<capture dir> ...] [--probe]
"""
import hashlib
import json
import pathlib
import sys
import time
from concurrent.futures import ThreadPoolExecutor


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 22), b''):
            h.update(chunk)
    return h.hexdigest()


def expected(folder):
    want = {}
    for line in open(folder / 'events.jsonl', encoding='utf-8'):
        e = json.loads(line)
        if e.get('event') != 'capture_buffered':
            continue
        for f in e['data']['response']['files']:
            want[f['name'] + '.straw'] = f['sha256']
    return want


def main():
    args = [a for a in sys.argv[2:] if not a.startswith('--')]
    probe = '--probe' in sys.argv
    out = []
    for d in args:
        folder = pathlib.Path(d)
        want = expected(folder)
        on_disk = sorted(p.name for p in folder.glob('*.straw'))
        names = sorted(want)[:2] if probe else sorted(want)
        t0 = time.time()
        with ThreadPoolExecutor(4) as ex:
            got = dict(zip(names, ex.map(lambda n: sha(folder / n), names)))
        bad = [n for n in names if got[n] != want[n].lower()]
        line = ('%s: journal %d RAWs, on disk %d .straw, hashed %d, mismatched %d, missing %d, extra %d, %.0f s'
                % (folder.name, len(want), len(on_disk), len(names), len(bad),
                   len(set(want) - set(on_disk)), len(set(on_disk) - set(want)), time.time() - t0))
        if probe:
            line += ' probe: ' + '; '.join('%s want %s got %s' % (n, want[n][:16], got[n][:16]) for n in names)
        print(line, flush=True)
        out.append(line)
        if bad:
            out.append('  first mismatches: ' + ', '.join(bad[:5]))
    pathlib.Path(sys.argv[1]).write_text('\n'.join(out) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
