"""Where does `sharpest` stand for each question of a file, one a line? python -B asked-ten.py SCRIPTS FILE...   Only looks; it writes no question down."""
import sys, io, contextlib
sys.path.insert(0, 'C:/strehl-scratch/impl/root'); import memguard; memguard.limit(2.5)
sys.path.insert(0, sys.argv[1])
import bench, pathlib
def names(q):
    with contextlib.redirect_stdout(io.StringIO()) as out: bench.help(q)
    return [l.split()[0] for l in out.getvalue().splitlines() if l.startswith('  ') and ('(a call)' in l or '(a page)' in l)]
for f in sys.argv[2:]:
    print('==', pathlib.Path(f).name)
    a = [(q, names(q)) for q in pathlib.Path(f).read_text('utf-8').splitlines() if q.strip()]
    for q, n in a: print('  ', q, '|', n[:5])
    print('first', sum(n[:1] == ['sharpest'] for _, n in a), 'among three', sum('sharpest' in n[:3] for _, n in a), 'of', len(a))
