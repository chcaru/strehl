"""Lane site-sdr round 3, item 3: a build of a paired photograph on a Python without numpy.

Makes two arms from round 2's scenario arm (repo-new-c: candidate 13's batch-1 pair and the others):
round 2 (34038912) and round 3, with the same ALBUMS, reduced to the pair alone. Each is run with numpy
made unimportable (a meta-path finder that refuses it), into an empty staging folder, with the libavif
stand-in for ffmpeg and the scratch candidate 13 history. Prints each exit code, whether a staging
folder was made, whether the manifest changed, and the build's last lines. Then round 3 again with
PHOTOS_SDR_LINEAR=off, which needs no numpy.

  python nonumpy.py <round-2 build_photos.py> <round-3 build_photos.py>
"""
import hashlib
import os
import shutil
import subprocess
import sys
from pathlib import Path

R2 = Path(r'C:\strehl-scratch\impl\site-sdr\round2')
S = Path(r'C:\strehl-scratch\impl\site-sdr\round3\nonumpy')
SHIM = r'C:\strehl-scratch\impl\site-sdr\bin\ffshim.cmd'
BLOCK = '''import sys, runpy
class NoNumpy:
    def find_spec(self, name, path=None, target=None):
        if name == "numpy" or name.startswith("numpy."):
            raise ImportError("numpy is blocked for this test")
sys.meta_path.insert(0, NoNumpy())
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
'''
PAIR = str(R2 / 'c13' / 'scen' / 'pair' / 'run-result-HDR.avif')


def arm(name, script):
    a = S / name
    if a.exists():
        shutil.rmtree(a)
    (a / 'tools' / 'photos').mkdir(parents=True)
    (a / 'app' / 'src' / 'data').mkdir(parents=True)
    text = Path(script).read_text(encoding='utf-8')
    start = text.index('ALBUMS: list[Album] = [')
    end = text.index('\n]\n', start) + 3
    block = f'ALBUMS: list[Album] = [\n    Album("real", files={{"pair": Path(r"{PAIR}")}}),\n]\n'
    (a / 'tools' / 'photos' / 'build_photos.py').write_text(text[:start] + block + text[end:], encoding='utf-8')
    shutil.copyfile(Path(script).with_name('excluded-photos.json'), a / 'tools' / 'photos' / 'excluded-photos.json')
    shutil.copyfile(R2 / 'photos-7b211ee2.json', a / 'app' / 'src' / 'data' / 'photos.json')
    return a


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


S.mkdir(parents=True, exist_ok=True)
(S / 'block.py').write_text(BLOCK, encoding='utf-8')
for name, script, linear in (('round2', sys.argv[1], None), ('round3', sys.argv[2], None),
                             ('round3-off', sys.argv[2], 'off')):
    a = arm(name, script)
    staging = S / f'staging-{name}'
    if staging.exists():
        shutil.rmtree(staging)
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('R2_', 'CLOUDFLARE_', 'AWS_'))}
    env.update(PHOTOS_STAGING_DIR=str(staging), FFMPEG_BIN=SHIM, LOCALAPPDATA=str(R2 / 'appdata-c13'))
    env.pop('PHOTOS_SDR_LINEAR', None)
    if linear:
        env['PHOTOS_SDR_LINEAR'] = linear
    manifest = a / 'app' / 'src' / 'data' / 'photos.json'
    before = sha(manifest)
    r = subprocess.run([sys.executable, str(S / 'block.py'), str(a / 'tools' / 'photos' / 'build_photos.py'), 'real'],
                       capture_output=True, text=True, env=env)
    out = (r.stdout + r.stderr).strip().splitlines()
    (S / f'log-{name}.txt').write_text('\n'.join(out) + f'\nexit {r.returncode}\n', encoding='utf-8')
    print(f'{name}: exit {r.returncode}; staging made: {staging.exists()}; manifest changed: {sha(manifest) != before}')
    for line in out[-3:]:
        print('   ', line)
