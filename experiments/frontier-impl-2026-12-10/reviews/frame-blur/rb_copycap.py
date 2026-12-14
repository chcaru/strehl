"""Review of lane frame-blur, seventh pass: a copy of a capture folder as a renamed or moved capture would be:
hard links to its RAW archives and copies of its records (the source is only read; its listing is compared).

  python rb_copycap.py <capture folder> <new folder>
"""
import json
import os
import pathlib
import shutil
import sys

src, dst = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])


def listing(d):
    return [(p.name, p.stat().st_size, p.stat().st_mtime_ns) for p in sorted(d.iterdir())]


before = listing(src)
if dst.exists():
    shutil.rmtree(dst)
dst.mkdir(parents=True)
n = 0
for p in src.iterdir():
    if p.name.endswith('.straw'):
        os.link(p, dst / p.name)
        n += 1
    elif p.is_file():
        shutil.copy2(p, dst / p.name)
print(json.dumps(dict(out=str(dst), linked=n, source_unchanged=listing(src) == before)))
