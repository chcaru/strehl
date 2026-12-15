"""Lane site-sdr: run the export example (site-sdr-export.rs) on the owner's photographs, read only.

Each photograph's edits are the recipe of the version Strehl recorded with the site's (or the review's)
HDR export, read from the owner's photo history and written to scratch. The library master is read in
place; every file goes to scratch. The library folder is listed (names, sizes, times) before and after.

  python export_dev.py <exe> <tag> [<tag> ...]
  python export_dev.py <exe> weevil-stale      the stale plant: weevil's seeded edits, exposure +0.5,
                                                SDR AVIF only
"""
import hashlib
import json
import os
import pathlib
import subprocess
import sys

LIB = pathlib.Path(r'C:\Users\chris\Pictures\Strehl')
HIST = pathlib.Path(os.environ['LOCALAPPDATA']) / 'Strehl' / 'photo-history'
DEV = pathlib.Path(r'C:\strehl-scratch\impl\site-sdr\dev')
BELOW_NORMAL = 0x00004000
PICS = {
    'weevil': ('strehl-1793781369068-68052-3', 'caa86055'),
    'white-scarab': ('strehl-1794242079224-12992-0', '2effdff7'),
    'longhorn': ('strehl-1794131223145-68328-2', '4ac05954'),
    'harl': ('strehl-1795373067952-16708-0', 'eadec774'),
    'moth': ('strehl-1796662060204-26336-0', 'd79a841b'),
    'scarab': ('strehl-1796501579584-8236-0', 'fb683417'),
}


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    return h.hexdigest()


def listing(folder):
    return [f'{p.relative_to(folder)}|{p.stat().st_size}|{p.stat().st_mtime_ns}'
            for p in sorted(folder.rglob('*'))]


exe = sys.argv[1]
for tag in sys.argv[2:]:
    stale = tag.endswith('-stale')
    base = tag[:-6] if stale else tag
    run, vid = PICS[base]
    src = LIB / run
    out = DEV / tag
    out.mkdir(parents=True, exist_ok=True)
    log = []
    if stale:
        recipe = json.loads((DEV / base / 'recipe-used.json').read_text(encoding='utf-8'))
        recipe['global']['exposure'] = recipe['global'].get('exposure', 0.0) + 0.5
        mode = ['sdr-only']
        log.append(f'recipe: {base} recipe-used.json with global.exposure +0.5')
    else:
        payload = next(HIST.glob(vid + '*.json'))
        recipe = json.loads(payload.read_text(encoding='utf-8'))['recipe']
        beside = json.loads((src / 'result.strehl-edits.json').read_text(encoding='utf-8'))
        mode = []
        log.append(f'recipe: version {payload.name}; equals result.strehl-edits.json beside the master: '
                   f'{beside == recipe}')
    rpath = out / 'recipe-in.json'
    rpath.write_text(json.dumps(recipe), encoding='utf-8')
    before = listing(src)
    cmd = [exe, str(src / 'master.tiff'), str(rpath), str(out), *mode]
    r = subprocess.run(cmd, capture_output=True, text=True, creationflags=BELOW_NORMAL)
    after = listing(src)
    log += [' '.join(cmd), f'exit {r.returncode}', r.stdout, r.stderr,
            f'library folder unchanged: {before == after} ({len(before)} entries)',
            f'master sha256 {sha(src / "master.tiff")}']
    for p in sorted(out.iterdir()):
        if p.suffix in ('.avif', '.tiff'):
            log.append(f'{p.name} sha256 {sha(p)} bytes {p.stat().st_size}')
    (out / 'export.log').write_text('\n'.join(log) + '\n', encoding='utf-8')
    print(tag, 'exit', r.returncode, 'folder unchanged', before == after, flush=True)
    if r.returncode != 0:
        print(r.stderr[-2000:])
