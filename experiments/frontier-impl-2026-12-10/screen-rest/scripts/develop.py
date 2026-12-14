"""Develop the owner's library pictures at full size with their own saved recipes (read only),
through the installed build's CLI copied to scratch. One sRGB TIFF per picture in scratch/dev/<tag>/.

  python develop.py <tag> [<tag> ...]
"""
import hashlib
import pathlib
import shutil
import subprocess
import sys

LIB = pathlib.Path('C:/Users/chris/Pictures/Strehl')
SCR = pathlib.Path('C:/strehl-scratch/impl/screen-rest')
CLI = SCR / 'bin' / 'strehl-cli.exe'
PICS = {
    'scarab': 'strehl-1796501579584-8236-0',
    'weevil': 'strehl-1796502948836-8236-1',
    'moth': 'strehl-1796662060204-26336-0',
    'harl': 'strehl-1795373067952-16708-0',
    'striped': 'strehl-1796517716087-30520-0',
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
    shutil.copyfile(src / 'result.strehl-edits.json', recipe)
    target = out / 'full.tiff'
    cmd = [str(CLI), 'develop', '--recipe', str(recipe), '--out', str(target), str(src / 'master.tiff')]
    r = subprocess.run(cmd, capture_output=True, text=True)
    (out / 'develop.log').write_text(' '.join(cmd) + f'\nexit {r.returncode}\n' + r.stdout + r.stderr)
    print(tag, 'exit', r.returncode, flush=True)
    if r.returncode != 0:
        print(r.stderr[-2000:])
        continue
    (out / 'sha256.txt').write_text(f'{sha(src / "master.tiff")} master {PICS[tag]}\n'
                                    f'{sha(recipe)} recipe\n{sha(target)} full.tiff\n')
    print((out / 'sha256.txt').read_text(), flush=True)
