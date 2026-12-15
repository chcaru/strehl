"""Lane site-sdr round 2, item 3: the review's argued failure, planted in scratch, and the new guard.

The macro album as on the site (its three real sources, read only) plus one new paired Strehl export
(candidate 13's batch 1, copies in scratch), with the committed manifest, in which the macro album
has HDR sizes. With the round-1 script (4488f3c) and this PC's ffmpeg:
  1. build_photos.py macro: expected to succeed (the pair needs no ffmpeg);
  2. the manifest's macro album: how many photographs still have HDR sizes;
  3. build_travel_assets.py macro --hdr-only: expected to stop at the new export;
  4. the manifest again.
Then the round-2 script on a fresh copy of the same manifest: expected to stop before writing, with the
manifest byte for byte as it was and no staging folder.

  python hdr_loss_plant.py <round-1 script> <round-2 script> <build_travel_assets.py>
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

S = Path(r'C:\strehl-scratch\impl\site-sdr\round2\plant')
PAIR = Path(r'C:\strehl-scratch\impl\site-sdr\round2\c13\scen\pair\run-result-HDR.avif')
APP = Path(r'C:\strehl-scratch\impl\site-sdr\round2\appdata-c13')
MANIFEST = Path(r'C:\strehl-scratch\impl\site-sdr\round2\photos-7b211ee2.json')
BELOW_NORMAL = 0x00004000


def arm(name, script, travel):
    a = S / name
    if a.exists():
        shutil.rmtree(a)
    (a / 'tools' / 'photos').mkdir(parents=True)
    (a / 'app' / 'src' / 'data').mkdir(parents=True)
    text = Path(script).read_text(encoding='utf-8')
    old = '        },\n    ),\n]\n'
    assert text.count(old) == 1, name
    text = text.replace(old, f'            "new-pair": Path(r"{PAIR}"),\n' + old)
    (a / 'tools' / 'photos' / 'build_photos.py').write_text(text, encoding='utf-8')
    shutil.copyfile(Path(travel), a / 'tools' / 'photos' / 'build_travel_assets.py')
    shutil.copyfile(Path(travel).with_name('excluded-photos.json'), a / 'tools' / 'photos' / 'excluded-photos.json')
    shutil.copyfile(MANIFEST, a / 'app' / 'src' / 'data' / 'photos.json')
    return a


def env(staging):
    e = {k: v for k, v in os.environ.items() if not k.upper().startswith(('R2_', 'CLOUDFLARE_', 'AWS_'))}
    e.update(PHOTOS_STAGING_DIR=str(staging), LOCALAPPDATA=str(APP))
    e.pop('FFMPEG_BIN', None)
    return e


def run(cmd, staging, log):
    r = subprocess.run([sys.executable, *cmd], capture_output=True, text=True, env=env(staging),
                       creationflags=BELOW_NORMAL)
    (S / log).write_text(' '.join(cmd) + f'\nexit {r.returncode}\n' + r.stdout + r.stderr, encoding='utf-8')
    return r.returncode


def hdr_count(a):
    m = json.loads((a / 'app' / 'src' / 'data' / 'photos.json').read_text(encoding='utf-8'))
    album = next(x for x in m['albums'] if x['id'] == 'macro')
    return sum(1 for p in album['photos'] if p.get('hdrSizes')), len(album['photos'])


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()[:12]


S.mkdir(parents=True, exist_ok=True)
r1 = arm('round1', sys.argv[1], sys.argv[3])
print('before: macro photographs with HDR sizes', hdr_count(r1))
code = run([str(r1 / 'tools' / 'photos' / 'build_photos.py'), 'macro'], S / 'staging-round1', 'log-round1-photos.txt')
print('round 1 build_photos exit', code, '| with HDR sizes', hdr_count(r1))
code = run([str(r1 / 'tools' / 'photos' / 'build_travel_assets.py'), 'macro', '--hdr-only',
            '--source', str(S / 'staging-round1'), '--output', str(S / 'hdr-round1')], S / 'staging-round1',
           'log-round1-travel.txt')
print('round 1 build_travel_assets exit', code, '| with HDR sizes', hdr_count(r1))

r2 = arm('round2', sys.argv[2], sys.argv[3])
before = sha(r2 / 'app' / 'src' / 'data' / 'photos.json')
code = run([str(r2 / 'tools' / 'photos' / 'build_photos.py'), 'macro'], S / 'staging-round2', 'log-round2-photos.txt')
print('round 2 build_photos exit', code, '| with HDR sizes', hdr_count(r2),
      '| manifest unchanged', before == sha(r2 / 'app' / 'src' / 'data' / 'photos.json'),
      '| staging made', (S / 'staging-round2').exists())
