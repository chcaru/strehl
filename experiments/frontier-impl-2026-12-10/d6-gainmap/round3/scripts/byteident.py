"""Lane d6-gainmap, requirement 1: with the switch off, every export is byte-identical to today's.

One of the owner's photographs (harlequin; master and saved recipe read only) through `develop` of candidate 10's
installed command line (copied to scratch) and of this branch's command line, in every format the command line
writes: HDR AVIF, SDR AVIF, TIFF, PNG, JPEG. SHA-256 of each pair. The new build runs twice: STREHL_GAIN_MAP unset,
and STREHL_GAIN_MAP=on without --gain-map (the switch alone changes nothing). Outputs are deleted after hashing.

  python byteident.py <new strehl-cli.exe>
"""
import hashlib
import os
import pathlib
import subprocess
import sys
import time

S = pathlib.Path('C:/strehl-scratch/impl/d6-gainmap')
OLD = S / 'bin' / 'strehl-cli-c10.exe'
NEW = pathlib.Path(sys.argv[1])
SRC = pathlib.Path('C:/Users/chris/Pictures/Strehl/strehl-1795373067952-16708-0')
OUT = S / 'byteident'
OUT.mkdir(exist_ok=True)
recipe = OUT / 'recipe.json'
recipe.write_bytes((SRC / 'result.strehl-edits.json').read_bytes())
CASES = [('hdr.avif', ['--hdr', '--quality', '90', '--speed', '10']),
         ('sdr.avif', ['--quality', '90', '--speed', '10']),
         ('out.tiff', []), ('out.png', []), ('out.jpg', ['--quality', '90'])]


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    return h.hexdigest()


def exe_sha(p):
    return sha(p)


lines = [f'old {OLD} {exe_sha(OLD)}', f'new {NEW} {exe_sha(NEW)}', f'master {sha(SRC / "master.tiff")}',
         f'recipe {sha(recipe)}']
ok = True
for name, extra in CASES:
    row = {}
    for arm, exe, env in (('c10', OLD, {}), ('new', NEW, {}), ('new-switch-on', NEW, {'STREHL_GAIN_MAP': 'on'})):
        target = OUT / f'{arm}-{name}'
        if target.exists():
            target.unlink()
        e = dict(os.environ)
        e.pop('STREHL_GAIN_MAP', None)
        e.update(env)
        t0 = time.time()
        r = subprocess.run([str(exe), 'develop', '--recipe', str(recipe), '--out', str(target), *extra,
                            str(SRC / 'master.tiff')], capture_output=True, text=True, env=e)
        dt = time.time() - t0
        row[arm] = (r.returncode, sha(target) if target.exists() else None, round(dt, 1))
        if target.exists():
            target.unlink()
    same = row['c10'][1] is not None and row['c10'][1] == row['new'][1] == row['new-switch-on'][1]
    ok &= same and all(v[0] == 0 for v in row.values())
    lines.append(f'{name}: ' + ' | '.join(f'{k} exit {v[0]} sha256 {v[1]} wall {v[2]} s' for k, v in row.items())
                 + f' | identical {same}')
    print(lines[-1], flush=True)
lines.append(f'ALL IDENTICAL: {ok}')
(S / 'results').mkdir(exist_ok=True)
(S / 'results' / 'byteident.txt').write_text('\n'.join(lines) + '\n')
print(lines[-1])
recipe.unlink()
