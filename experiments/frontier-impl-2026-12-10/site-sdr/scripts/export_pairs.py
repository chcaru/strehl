"""Lane site-sdr: an HDR and an SDR export of the same saved edits, into scratch.

Each photograph's edits are the recipe of the version Strehl recorded with the site's HDR export (read
only from the owner's photo history), written to scratch. Candidate 10's command line develops the
library master in place (read only) into scratch: once as the owner's HDR preset (AVIF, Rec.2020 PQ,
quality 100, speed 2, full size), once as its SDR twin (AVIF, sRGB, quality 100, speed 2, full size).
Each library folder is listed before and after, to show that nothing was written beside the master.

  python export_pairs.py <tag> [<tag> ...]
"""
import hashlib
import json
import os
import pathlib
import subprocess
import sys

CLI = pathlib.Path(r'C:\strehl-scratch\impl\integration\c10\package\strehl-cli.exe')
LIB = pathlib.Path(r'C:\Users\chris\Pictures\Strehl')
HIST = pathlib.Path(os.environ['LOCALAPPDATA']) / 'Strehl' / 'photo-history'
OUT = pathlib.Path(r'C:\strehl-scratch\impl\site-sdr\exports')
BELOW_NORMAL = 0x00004000

# tag: (library run folder, version recorded with the site's or the review's HDR export)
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
    rows = []
    for p in sorted(folder.rglob('*')):
        st = p.stat()
        rows.append(f'{p.relative_to(folder)}|{st.st_size}|{st.st_mtime_ns}')
    return rows


for tag in sys.argv[1:]:
    run, vid = PICS[tag]
    src = LIB / run
    out = OUT / tag
    out.mkdir(parents=True, exist_ok=True)
    payload = next(HIST.glob(vid + '*.json'))
    saved = json.loads(payload.read_text(encoding='utf-8'))
    recipe = out / 'recipe.json'
    recipe.write_text(json.dumps(saved['recipe']), encoding='utf-8')
    beside = json.loads((src / 'result.strehl-edits.json').read_text(encoding='utf-8'))
    same = beside == saved['recipe']
    before = listing(src)
    log = [f'version {payload.name}', f'recipe equals result.strehl-edits.json: {same}']
    for name, extra in (('hdr.avif', ['--hdr', '--color-space', 'rec2020']), ('sdr.avif', ['--color-space', 'srgb'])):
        target = out / name
        if target.exists():
            log.append(f'{name} exists, kept')
            continue
        cmd = [str(CLI), 'develop', '--recipe', str(recipe), *extra, '--quality', '100', '--speed', '2',
               '--out', str(target), str(src / 'master.tiff')]
        r = subprocess.run(cmd, capture_output=True, text=True, creationflags=BELOW_NORMAL)
        log.append(' '.join(cmd))
        log.append(f'exit {r.returncode}')
        log.append(r.stdout[-3000:] + r.stderr[-3000:])
        print(tag, name, 'exit', r.returncode, flush=True)
    after = listing(src)
    log.append(f'library folder unchanged: {before == after} ({len(before)} entries)')
    log.append(f'master sha256 {sha(src / "master.tiff")}')
    for name in ('hdr.avif', 'sdr.avif'):
        if (out / name).exists():
            log.append(f'{name} sha256 {sha(out / name)} bytes {(out / name).stat().st_size}')
    (out / 'export.log').write_text('\n'.join(log) + '\n', encoding='utf-8')
    print(tag, 'recipe same as beside:', same, 'folder unchanged:', before == after, flush=True)
