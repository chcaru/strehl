"""Lane site-sdr: the pair album, the guard's plants, a scratch Strehl history and the arms that build them.

Folders (all in scratch, the photographs hard-linked from dev/<tag>/):
- pairs/<tag>/<tag>-result-HDR.avif and <tag>-result-SDR.avif: the six photographs' pairs.
- plants/<case>/weevil-result-HDR.avif with a planted weevil-result-SDR.avif:
  stale        the weevil's SDR export from other edits (exposure +0.5), recorded against those edits;
  separate     the same edits, recorded against a second version (a separate export); its bytes are
               a re-encode of the SDR export (Pillow, quality 95), so no other record shares them;
  unrecorded   an SDR file Strehl never recorded (a re-encode at quality 90);
  hdr-twin     the HDR file itself under the SDR name;
  small        the SDR export re-encoded at 2000 px, recorded as a 2000 px SDR export;
  other-photo  the white scarab's SDR export (same frame size), recorded against its own edits.
- appdata/Strehl/projects.json and photo-history/: what the desktop's Export batch records
  (photo-history.rs, record_export; workspace-history.rs, photo_versions and photo_exports): one
  version per photograph with the edits used (dev/<tag>/recipe-used.json) and the identity fields of
  the owner's version of the same photograph, and an export record per file (path, bytes, SHA-256,
  settings), both files of a pair against one version, as one batch records them. Nothing here is
  the owner's history; the owner's files are read only.
- repo-old-p, repo-new-p: the old and new scripts with ALBUMS replaced, identically, by these two
  albums.
"""
import hashlib
import json
import os
import pathlib
import secrets
import shutil
import time

from PIL import Image
import pillow_avif  # noqa: F401

S = pathlib.Path(r'C:\strehl-scratch\impl\site-sdr')
DEV = S / 'dev'
OWNER_HIST = pathlib.Path(os.environ['LOCALAPPDATA']) / 'Strehl' / 'photo-history'
APP = S / 'appdata' / 'Strehl'
TAGS = {'weevil': 'caa86055', 'white-scarab': '2effdff7', 'longhorn': '4ac05954',
        'harl': 'eadec774', 'moth': 'd79a841b', 'scarab': 'fb683417'}
HDR = {'format': 'avif', 'color_space': 'rec2020', 'hdr': True, 'quality': 100, 'speed': 2}
SDR = {'format': 'avif', 'color_space': 'srgb', 'hdr': False, 'quality': 100, 'speed': 2}
NOW = int(time.time())


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 22), b''):
            h.update(b)
    return h.hexdigest()


def link(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        dst.unlink()
    os.link(src, dst)


versions, exports = [], []
(APP / 'photo-history').mkdir(parents=True, exist_ok=True)


def version(tag, recipe, name='Export batch', created=NOW):
    owner = json.loads(next(OWNER_HIST.glob(TAGS[tag] + '*.json')).read_text(encoding='utf-8'))['version']
    v = {k: owner[k] for k in ('owner', 'photo', 'decoded_source', 'loaded_sha256')}
    v.update(id=secrets.token_hex(16), name=name, created=created)
    versions.append(v)
    (APP / 'photo-history' / f'{v["id"]}.json').write_text(
        json.dumps({'format': 1, 'version': v, 'recipe': recipe}), encoding='utf-8')
    return v['id']


def record(vid, path, settings):
    exports.append({'id': secrets.token_hex(16), 'version': vid, 'path': str(path), 'created': NOW,
                    'settings': settings, 'bytes': path.stat().st_size, 'sha256': sha(path)})


pairs = {}
for tag in TAGS:
    recipe = json.loads((DEV / tag / 'recipe-used.json').read_text(encoding='utf-8'))
    hdr, sdr = S / 'pairs' / tag / f'{tag}-result-HDR.avif', S / 'pairs' / tag / f'{tag}-result-SDR.avif'
    link(DEV / tag / 'hdr.avif', hdr)
    link(DEV / tag / 'sdr.avif', sdr)
    va = version(tag, recipe)
    record(va, hdr, HDR)
    record(va, sdr, SDR)
    pairs[tag] = hdr

plants = {}
weevil_recipe = json.loads((DEV / 'weevil' / 'recipe-used.json').read_text(encoding='utf-8'))
stale_recipe = json.loads((DEV / 'weevil-stale' / 'recipe-used.json').read_text(encoding='utf-8'))
for case in ('stale', 'separate', 'unrecorded', 'hdr-twin', 'small', 'other-photo'):
    hdr = S / 'plants' / case / 'weevil-result-HDR.avif'
    twin = hdr.with_name('weevil-result-SDR.avif')
    link(DEV / 'weevil' / 'hdr.avif', hdr)
    plants[case] = hdr
    if case == 'stale':
        link(DEV / 'weevil-stale' / 'sdr.avif', twin)
        # As if exported three days before the HDR file, from the edits of then.
        record(version('weevil', stale_recipe, 'Export batch (older edits)', NOW - 3 * 86400), twin, SDR)
    elif case in ('separate', 'unrecorded'):
        if twin.exists():
            twin.unlink()
        with Image.open(DEV / 'weevil' / 'sdr.avif') as im:
            im.convert('RGB').save(twin, format='AVIF', quality=95 if case == 'separate' else 90)
        if case == 'separate':
            record(version('weevil', weevil_recipe, 'Export batch (again)', NOW + 3600), twin, SDR)
    elif case == 'hdr-twin':
        link(DEV / 'weevil' / 'hdr.avif', twin)
    elif case == 'small':
        if twin.exists():
            twin.unlink()
        with Image.open(DEV / 'weevil' / 'sdr.avif') as im:
            im.convert('RGB').resize((2000, 1333), Image.LANCZOS).save(twin, format='AVIF', quality=90)
        record(versions[0]['id'], twin, dict(SDR, resize={'long_edge': 2000, 'filter': 'mitchell'}))
    elif case == 'other-photo':
        link(DEV / 'white-scarab' / 'sdr.avif', twin)
        # Recorded already, against the white scarab's own version (the pairs above).
(APP / 'projects.json').write_text(json.dumps({'format': 2, 'photo_versions': versions,
                                                'photo_exports': exports}, indent=1), encoding='utf-8')
(S / 'appdata-empty').mkdir(exist_ok=True)

block = 'ALBUMS: list[Album] = [\n'
block += f'    Album("pairs", files={{{", ".join(f"{k!r}: Path(r{chr(34)}{v}{chr(34)})" for k, v in pairs.items())}}}),\n'
block += f'    Album("plants", files={{{", ".join(f"{k!r}: Path(r{chr(34)}{v}{chr(34)})" for k, v in plants.items())}}}),\n'
block += ']\n'
for arm in ('repo-old', 'repo-new'):
    a, b = S / arm, S / (arm + '-p')
    if b.exists():
        shutil.rmtree(b)
    shutil.copytree(a, b)
    script = b / 'tools' / 'photos' / 'build_photos.py'
    text = script.read_text(encoding='utf-8')
    start = text.index('ALBUMS: list[Album] = [\n')
    end = text.index('\n]\n', start) + 3
    text = text[:start] + block + text[end:]
    script.write_text(text, encoding='utf-8')
    print(arm + '-p written')
print(len(versions), 'versions,', len(exports), 'export records in', APP)
