"""Lane site-sdr: every tenth photograph of the Stockholm and Spain albums, copied into scratch, and
sampled arms of the old and new scripts that read those copies.

The two arms differ from repo-old and repo-new only by the album folders named in ALBUMS (the same
substitution in both). Photo IDs come from file names, so they are the real albums' IDs.
"""
import pathlib
import shutil

S = pathlib.Path(r'C:\strehl-scratch\impl\site-sdr')
EXTS = {'.avif', '.jpg', '.jpeg', '.png'}
for album in ('stockholm', 'spain'):
    src = pathlib.Path(r'D:\edited') / album
    dst = S / 'samples' / album
    dst.mkdir(parents=True, exist_ok=True)
    files = sorted(p for p in src.iterdir() if p.is_file() and p.suffix.lower() in EXTS)
    picked = files[::10]
    for p in picked:
        if not (dst / p.name).exists():
            shutil.copy2(p, dst / p.name)
    print(album, len(files), 'files,', len(picked), 'copied')
for arm in ('repo-old', 'repo-new'):
    a, b = S / arm, S / (arm + '-s')
    if b.exists():
        shutil.rmtree(b)
    shutil.copytree(a, b)
    script = b / 'tools' / 'photos' / 'build_photos.py'
    text = script.read_text(encoding='utf-8')
    for album in ('stockholm', 'spain'):
        old = f'Path(r"D:\\edited\\{album}")'
        assert text.count(old) == 1, (arm, album)
        text = text.replace(old, f'Path(r"{S / "samples" / album}")')
    script.write_text(text, encoding='utf-8')
    print(arm + '-s written')
