"""Round 2 review of site-sdr: identity arms on a fresh sample, every photograph encoded in both arms.

Sample: from each folder album, every tenth file by name starting at the sixth (files[5::10]), a
different tenth from the lane's (files[::10]), copied with their times into scratch; the macro album
as it stands (its real sources, read only). History: one copy of the owner's projects.json (read once)
in a scratch LOCALAPPDATA, so the new script reads real records for the macro sources. Arms: old
(7b211ee2) and round 2 (34038912), ALBUMS changed only in the three folder paths. Writes only in scratch.
"""
import shutil
from pathlib import Path

R = Path(r'C:\strehl-scratch\impl\review-site\r2')
EXTS = {'.avif', '.jpg', '.jpeg', '.png'}
SAMPLE = R / 'samples'
for album in ('sf', 'stockholm', 'spain'):
    src = Path(r'D:\edited') / album
    files = sorted(p for p in src.iterdir() if p.is_file() and p.suffix.lower() in EXTS)
    dst = SAMPLE / album
    dst.mkdir(parents=True)
    for p in files[5::10]:
        shutil.copy2(p, dst / p.name)
    print(album, len(files), 'files,', len(files[5::10]), 'copied')
hist = R / 'hist-owner' / 'Strehl'
hist.mkdir(parents=True)
shutil.copyfile(Path(r'C:\Users\chris\AppData\Local\Strehl\projects.json'), hist / 'projects.json')
for label, wt in (('old', 'review-site-old'), ('new', 'review-site')):
    base = Path(r'C:\strehl-scratch\impl\wt') / wt
    arm = R / f'ident-{label}'
    (arm / 'tools' / 'photos').mkdir(parents=True)
    (arm / 'app' / 'src' / 'data').mkdir(parents=True)
    text = (base / 'tools' / 'photos' / 'build_photos.py').read_text(encoding='utf-8')
    for album in ('sf', 'stockholm', 'spain'):
        old = f'Path(r"D:\\edited\\{album}")'
        assert text.count(old) == 1, (label, album)
        text = text.replace(old, f'Path(r"{SAMPLE / album}")')
    (arm / 'tools' / 'photos' / 'build_photos.py').write_text(text, encoding='utf-8')
    shutil.copyfile(base / 'tools' / 'photos' / 'excluded-photos.json', arm / 'tools' / 'photos' / 'excluded-photos.json')
    shutil.copyfile(base / 'app' / 'src' / 'data' / 'photos.json', arm / 'app' / 'src' / 'data' / 'photos.json')
    print(arm)
