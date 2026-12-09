"""Single-plane maps: python singles.py <map.warpmap.txt> <outdir> <k> [<k> ...]
Every plane but k refused (as the audit's mkmap.py, from an explicit map file); writes <outdir>/p<k>.warpmap.txt."""
import pathlib
import sys

src, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
lines = src.read_text().splitlines()
for k in map(int, sys.argv[3:]):
    o = []
    for line in lines:
        head = line.split(' ', 1)[0]
        if head.isdigit() and int(head) != k and ' placed ' in line:
            line = f'{head} refused placement-single-plane'
        o.append(line)
    (out / f'p{k}.warpmap.txt').write_text('\n'.join(o) + '\n')
    print('plane', k)
