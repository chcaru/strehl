"""Lane d6-gainmap: develop three of the owner's pictures (read only) with their saved recipes through
candidate 10's command line, copied to scratch. Once as a 16-bit SDR TIFF (sRGB, the SDR export's pixels,
lossless) and once as an HDR AVIF (PQ, Rec.2020, quality 100, speed 10: the HDR export's pixels, as close to
lossless as the product writes). Full size: the command line has no reduced export.

  python develop.py <tag> [<tag> ...]
"""
import hashlib
import pathlib
import subprocess
import sys
import time

LIB = pathlib.Path('C:/Users/chris/Pictures/Strehl')
SCR = pathlib.Path('C:/strehl-scratch/impl/d6-gainmap')
CLI = SCR / 'bin' / 'strehl-cli.exe'
PICS = {
    'harl': 'strehl-1795373067952-16708-0',
    'moth': 'strehl-1796662060204-26336-0',
    'scarab': 'strehl-1796501579584-8236-0',
}


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    return h.hexdigest()


for tag in sys.argv[1:]:
    src = LIB / PICS[tag]
    out = SCR / 'dev' / tag
    out.mkdir(parents=True, exist_ok=True)
    recipe = out / 'recipe.json'
    recipe.write_bytes((src / 'result.strehl-edits.json').read_bytes())
    for name, extra in (('full.tiff', []), ('full-hdr.avif', ['--hdr', '--quality', '100', '--speed', '10'])):
        target = out / name
        if target.exists():
            continue
        cmd = [str(CLI), 'develop', '--recipe', str(recipe), '--out', str(target)] + extra + [str(src / 'master.tiff')]
        t0 = time.time()
        r = subprocess.run(cmd, capture_output=True, text=True)
        dt = time.time() - t0
        (out / f'{name}.log').write_text(' '.join(cmd) + f'\nexit {r.returncode}\nwall {dt:.1f} s\n' + r.stdout + r.stderr)
        print(tag, name, 'exit', r.returncode, f'{dt:.1f} s', flush=True)
        if r.returncode != 0:
            print(r.stderr[-2000:])
            sys.exit(1)
    with open(SCR / 'results' / 'identities.txt', 'a') as f:
        f.write(f'{tag} master {sha(src / "master.tiff")} recipe {sha(recipe)}\n')
        for name in ('full.tiff', 'full-hdr.avif'):
            f.write(f'{tag} {name} {sha(out / name)}\n')
