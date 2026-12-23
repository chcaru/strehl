"""scan-jav.py for the second jewel beetle: any capture, and the places of the cubes from the command line.

Changed in memory, by the replacements below: only every second plane has a short exposure here, so planes without one take part too. Where such a plane is
over 0.72 of the pin its light is cut off there; the places looked at with this scan are dark ones.

    python -B scan-st.py <refscan.py> <capture> <map> <depth json> <out folder> [<x>,<y> ...]        under the lock: reads the RAW files
"""
import importlib.util
import pathlib
import sys

sys.dont_write_bytecode = True
src, cap, mp, depth, out, *wins = sys.argv[1:]
spec = importlib.util.spec_from_file_location('refscan', src)
R = importlib.util.module_from_spec(spec)
text = pathlib.Path(src).read_text(encoding='utf-8')
for a, b, n in (('if p in short and index', 'if index', 1), ('short[p]', 'short.get(p, {})', 2)):
    assert text.count(a) == n, (a, text.count(a))
    text = text.replace(a, b)
exec(compile(text, src, 'exec'), R.__dict__)
R.MINE = pathlib.Path('C:/strehl-scratch/impl/qf-review-hazerule')
R.chosen_map = lambda tag: pathlib.Path(mp)


class Depth(type(pathlib.Path())):
    """Any path built from the program folder's runs leads to the depth file given here."""

    def __truediv__(self, other):
        return pathlib.Path(depth) if other == 'result.depth.json' else type(self)(super().__truediv__(other))


R.TOOL = str(R.SCR / 'bin' / 'strehl-raw-archive.exe')
R.SCR = Depth(R.SCR)
R.main(out, cap, 'st', *wins)
