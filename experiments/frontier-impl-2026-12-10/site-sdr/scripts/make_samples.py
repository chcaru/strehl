"""Lane site-sdr: every tenth photograph of the Spain album (by file name), copied into scratch, and
sampled arms of the old and the final new script that read those copies. The full album (541) was
started and stopped for time; SF, Stockholm and macro were built in full.

The two arms differ from repo-old and repo-new only by the Spain folder named in ALBUMS (the same
substitution in both). Photo IDs come from file names, so they are the real album's IDs.
"""
import pathlib
import shutil

S = pathlib.Path(r'C:\strehl-scratch\impl\site-sdr')
EXTS = {'.avif', '.jpg', '.jpeg', '.png'}
src = pathlib.Path(r'D:\edited\spain')
dst = S / 'samples' / 'spain'
dst.mkdir(parents=True, exist_ok=True)
files = sorted(p for p in src.iterdir() if p.is_file() and p.suffix.lower() in EXTS)
picked = files[::10]
for p in picked:
    if not (dst / p.name).exists():
        shutil.copy2(p, dst / p.name)
print('spain', len(files), 'files,', len(picked), 'copied')
for arm in ('repo-old', 'repo-new'):
    b = S / (arm + '-s')
    if b.exists():
        shutil.rmtree(b)
    (b / 'tools' / 'photos').mkdir(parents=True)
    (b / 'app' / 'src' / 'data').mkdir(parents=True)
    for name in ('build_photos.py', 'excluded-photos.json'):
        shutil.copyfile(S / arm / 'tools' / 'photos' / name, b / 'tools' / 'photos' / name)
    shutil.copyfile(S / 'repo-new-final' / 'app' / 'src' / 'data' / 'photos.json', b / 'app' / 'src' / 'data' / 'photos.json')
    script = b / 'tools' / 'photos' / 'build_photos.py'
    text = script.read_text(encoding='utf-8')
    old = 'Path(r"D:\\edited\\spain")'
    assert text.count(old) == 1, arm
    script.write_text(text.replace(old, f'Path(r"{dst}")'), encoding='utf-8')
    print(arm + '-s written')
