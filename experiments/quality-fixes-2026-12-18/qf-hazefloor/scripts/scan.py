"""The haze review's reference from the raws (its refscan.py) for one more capture, as its scan-st.py runs it; changed in memory: where the
temporary files, the map and the depth file lie. Planes without a short exposure take part.

    python -B scan.py <refscan.py> <capture> <map> <depth json> <out folder> [<x>,<y> ...]        under the lock: reads the RAW files
"""
import importlib.util
import pathlib
import sys

sys.dont_write_bytecode = True
src, cap, mp, depth, out, *wins = sys.argv[1:]
R = importlib.util.module_from_spec(importlib.util.spec_from_file_location('refscan', src))
text = pathlib.Path(src).read_text(encoding='utf-8')
for a, b, n in (('if p in short and index', 'if index', 1), ('short[p]', 'short.get(p, {})', 2),
                ("mp, depth = chosen_map(tag), SCR / 'runs' / tag / 'result.depth.json'", 'mp, depth = MAP, DEPTH', 1)):
    assert text.count(a) == n, (a, text.count(a))
    text = text.replace(a, b)
exec(compile(text, src, 'exec'), R.__dict__)
R.MINE, R.MAP, R.DEPTH = pathlib.Path('G:/strehl-work/qf-hazefloor'), pathlib.Path(mp), pathlib.Path(depth)
(R.MINE / 'local').mkdir(parents=True, exist_ok=True)
R.main(out, cap, '', *wins)
