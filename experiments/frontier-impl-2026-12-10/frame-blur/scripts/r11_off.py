"""Lane frame-blur, round 11: off is nothing, end to end.

  python r11_off.py strip <cache with record> <cache without record>
  python r11_off.py compare <render log a> <render log b>

strip: copies a checker's cache, leaving out of its plane journal (follow/*.jsonl) the `stack_smear` lines only, so
the two caches differ by the stored verdict alone.
compare: the two render logs line by line, with every number and the render's own folder masked (timings, sizes,
paths), as multisets (the order of lines written by threads varies); prints the lines that still differ and whether a "moved" line is in either.
"""
import pathlib
import re
import shutil
import sys

if sys.argv[1] == 'strip':
    src, dst = pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])
    shutil.copytree(src, dst)
    n = 0
    for j in (dst / 'follow').glob('*.jsonl'):
        lines = j.read_text(encoding='utf-8').splitlines(keepends=True)
        kept = [l for l in lines if '"stack_smear"' not in l]
        n += len(lines) - len(kept)
        j.write_text(''.join(kept), encoding='utf-8')
    print('records left out:', n)
else:
    a, b = pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3])

    def norm(p):
        tag = p.parent.name
        out = []
        for l in p.read_text(encoding='utf-8', errors='replace').splitlines():
            l = l.replace(tag, '<run>')
            l = re.sub(r'[0-9a-f]{16,}', '<hash>', l)
            l = re.sub(r'\d+(\.\d+)?', '<n>', l)
            out.append(l)
        return out

    import collections
    x, y = norm(a)[1:], norm(b)[1:]  # the first line is the wrapper's own (its arms)
    cx, cy = collections.Counter(x), collections.Counter(y)
    only_a, only_b = cx - cy, cy - cx
    print('lines %d / %d; as multisets after masking numbers and folders (order is the threads\'), only in a: %d, '
          'only in b: %d' % (len(x), len(y), sum(only_a.values()), sum(only_b.values())))
    for l in list(only_a)[:5]:
        print('  a only: %s' % l[:150])
    for l in list(only_b)[:5]:
        print('  b only: %s' % l[:150])
    print('moved lines:', sum(l.startswith('moved') for l in x), sum(l.startswith('moved') for l in y))
