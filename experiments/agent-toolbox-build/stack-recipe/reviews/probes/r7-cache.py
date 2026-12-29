"""Round seven: what goes with Strehl's cache and what stays, by ending, age, second name and depth; and the endings that the engine's source gives there."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\wt\tb-review-stackrecipe\scripts')
import os, pathlib, re, shutil, time
from bench import withstack_make as make
S = pathlib.Path(r'G:\strehl-work\tb-review-stackrecipe'); here = pathlib.Path(os.environ['TEMP'])
own = make.Own(here / make.new_name()); c = own.folder('cache'); (c / 'gpu').mkdir(); (c / 'infocus/run-0').mkdir(parents=True); (c / 'lib').mkdir()
for n in ('gpu/key-0', 'gpu/t.ok', 'x.warpmap.txt', 'infocus/run-0/a.survey', 'Makefile', '.gitignore', 'notes.TXT', 'my.json', 'my.bin', 'my.lock', 'my.toml', 'my.csv', 'my.md', 'my.tif', 'my.npy', 'lib/list.txt', 'lib/p.png', 'half.12.tmp', 'k.partial-12'): (c / n).write_bytes(b'x')
(c / 'old.txt').write_bytes(b'x'); os.utime(c / 'old.txt', (1.7e9, 1.7e9)); (here / 'outside.txt').write_bytes(b'x'); (c / 'two.txt').unlink(True); os.link(here / 'outside.txt', c / 'two.txt')
went = own.came('cache'); (c / 'after.txt').write_bytes(b'x'); left = own.clear()
print('goes :', went); print('stays:', sorted(p.relative_to(c).as_posix() for p in c.rglob('*') if p.is_file())); print('said :', left)
src = pathlib.Path(r'C:\strehl-scratch\impl\wt\tb-review-stackrecipe\crates'); rows = []
for f in sorted(src.rglob('*.rs')):
    t = f.read_text('utf-8')
    if 'tests' in f.name or 'tests' in f.parts: continue
    for m in re.finditer(r'(?<!default_)(?<!fn )cache_root\(\)', t):
        line = t.count('\n', 0, m.start()) + 1
        if not t.splitlines()[line - 1].lstrip().startswith('//'): rows.append((f.relative_to(src).as_posix(), line, re.findall(r'\.join\(\s*(?:format!\()?"([^"]+)"|\.json', t[m.end():m.end() + 160])))
print(len(rows), 'uses of cache_root() in the engine, tests and comments apart'); [print('   ', *r) for r in rows]
