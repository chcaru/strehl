"""Bring the round's pictures from scratch into the record, and point the text at them.

    python pictures.py copy      copy C:/strehl-scratch/frontier/shared/<lane>/ to pictures/<lane>/
    python pictures.py text      rewrite the scratch paths in the records and the specification files

copy: every file is kept. PNGs over 1 MB (overviews and wide panels) are stored as JPEG, quality 95, no
chroma subsampling, under the same name with `.jpg`; smaller PNGs (the native crops) stay lossless. The
names converted are written to pictures/converted.txt, which `text` reads.

text: in experiments/frontier-2026-12-10/*.md and docs/proposals/2026-12-image-quality-frontier*: the
scratch folder `C:\\strehl-scratch\\frontier\\shared\\` (either slash) becomes
`experiments/frontier-2026-12-10/pictures/`, and a converted file's `name.png` becomes `name.jpg`.
"""
import pathlib
import re
import shutil
import sys

from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[1]
SRC = pathlib.Path('C:/strehl-scratch/frontier/shared')
DST = HERE / 'pictures'
LIMIT = 1_000_000


def copy():
    converted = []
    n = size = 0
    for f in sorted(SRC.rglob('*')):
        if not f.is_file():
            continue
        rel = f.relative_to(SRC)
        out = DST / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        if f.suffix.lower() == '.png' and f.stat().st_size > LIMIT:
            out = out.with_suffix('.jpg')
            im = Image.open(f)
            if im.mode not in ('RGB', 'L'):
                im = im.convert('RGB')
            im.save(out, quality=95, subsampling=0, optimize=True)
            converted.append(rel.as_posix())
        else:
            shutil.copy2(f, out)
        n += 1
        size += out.stat().st_size
    (DST / 'converted.txt').write_text('\n'.join(converted) + '\n', encoding='utf-8')
    print('%d files, %.1f MB; %d stored as JPEG' % (n, size / 1e6, len(converted)))


def text():
    converted = [l for l in (DST / 'converted.txt').read_text(encoding='utf-8').splitlines() if l]
    names = {pathlib.PurePosixPath(c).name: pathlib.PurePosixPath(c).with_suffix('.jpg').name for c in converted}
    files = sorted(HERE.glob('*.md')) + sorted((REPO / 'docs/proposals').glob('2026-12-image-quality-frontier*.md')) \
        + sorted((REPO / 'docs/proposals/2026-12-image-quality-frontier').glob('*.md'))
    pat = re.compile(r'C:[\\/]+strehl-scratch[\\/]+frontier[\\/]+shared[\\/]*((?:[A-Za-z0-9_.*<>-]+[\\/]?)*)')
    total = 0
    for f in files:
        s = f.read_text(encoding='utf-8')

        def fix(m):
            tail = m.group(1).replace('\\', '/')
            return 'experiments/frontier-2026-12-10/pictures/' + tail
        t = pat.sub(fix, s)
        for old, new in names.items():
            t = t.replace(old, new)
        if t != s:
            f.write_text(t, encoding='utf-8', newline='\n')
            total += 1
            print('rewrote', f.relative_to(REPO))
    print(total, 'files rewritten')


if __name__ == '__main__':
    {'copy': copy, 'text': text}[sys.argv[1]]()
