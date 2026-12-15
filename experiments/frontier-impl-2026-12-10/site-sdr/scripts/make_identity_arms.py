"""Lane site-sdr round 2, item 8: arms for a real, fully encoded identity check, old script against new.

Every tenth photograph by file name of the SF, Stockholm and Spain albums, Spain's one SDR source
(DSC00861-654), and the whole disabled Destin album are copied (read only) into scratch; the macro album
keeps its real sources. Both arms are the scripts with the same folder substitutions in ALBUMS. Builds
then run into empty staging folders, so nothing can come from a cache.

  python make_identity_arms.py <old build_photos.py> <new build_photos.py>
"""
import shutil
import sys
from pathlib import Path

S = Path(r'C:\strehl-scratch\impl\site-sdr\round2\ident')
MANIFEST = Path(r'C:\strehl-scratch\impl\site-sdr\round2\photos-7b211ee2.json')
EXTS = {'.avif', '.jpg', '.jpeg', '.png'}
ALBUMS = {'sf': 10, 'stockholm': 10, 'spain': 10, 'destin': 1}
EXTRA = {'spain': ['DSC00861-654.avif']}

subs = {}
for album, step in ALBUMS.items():
    src = Path(r'D:\edited') / album
    dst = S / 'src' / album
    dst.mkdir(parents=True, exist_ok=True)
    files = sorted(p for p in src.iterdir() if p.is_file() and p.suffix.lower() in EXTS)
    picked = files[::step] + [src / n for n in EXTRA.get(album, []) if src / n not in files[::step]]
    for p in picked:
        if not (dst / p.name).exists():
            shutil.copy2(p, dst / p.name)
    subs[f'Path(r"D:\\edited\\{album}")'] = f'Path(r"{dst}")'
    print(album, len(files), 'files,', len(picked), 'copied')
for arm, script in (('old', sys.argv[1]), ('new', sys.argv[2])):
    a = S / f'repo-{arm}'
    if a.exists():
        shutil.rmtree(a)
    (a / 'tools' / 'photos').mkdir(parents=True)
    (a / 'app' / 'src' / 'data').mkdir(parents=True)
    text = Path(script).read_text(encoding='utf-8')
    for old, new in subs.items():
        assert text.count(old) == 1, (arm, old)
        text = text.replace(old, new)
    (a / 'tools' / 'photos' / 'build_photos.py').write_text(text, encoding='utf-8')
    shutil.copyfile(Path(sys.argv[2]).with_name('excluded-photos.json'), a / 'tools' / 'photos' / 'excluded-photos.json')
    shutil.copyfile(MANIFEST, a / 'app' / 'src' / 'data' / 'photos.json')
    print(arm, 'arm written')
