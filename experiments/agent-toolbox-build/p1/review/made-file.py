"""Does `renders` read the file that step S2's engine writes beside a master?

    BENCH_STORE=<a folder of your own> python made-file.py [<a real master.tiff.made.toml> ..]
A real record is copied beside a small made master with only its `picture_sha256` changed to that master's. One more is
written by hand in the engine's form (recipe-run.rs on main: `[[switch]]` rows; `owed` in the recipe's words).
"""
import contextlib, io, os, pathlib, re, shutil, sys
os.environ['OPENCV_LOG_LEVEL'] = 'ERROR'
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[4] / 'scripts'))
from bench import photograph as ph, small
from bench.picture import renders, stack

HAND = '''format = 1
picture = "master.tiff"
picture_sha256 = "0"
program_sha256 = "00"
marks = []
owed = []
[[switch]]
name = "STREHL_GLINT_LAYER_RING"
value = "layer"
[[switch]]
name = "STREHL_PYRAMID_COARSE_EVIDENCE"
value = "relative-contrast"
[[switch]]
name = "STREHL_SITE_HITS"
value = "reject"
'''
MARKED = HAND.replace('marks = []\nowed = []', 'marks = ["NOT CLEARED"]\nowed = ["glint_ring = layer: NOT CLEARED: a stack", '
                      '"haze = relative-contrast: NOT CLEARED: a stack", "strikes = reject: NOT TIMED: both folds"]')
texts = {f'real-{i}': pathlib.Path(p).read_text('utf-8') for i, p in enumerate(sys.argv[1:], 1)}
texts |= {'three-cures-all-cleared': HAND, 'three-cures-still-marked': MARKED}
room = ph.home() / 'made-files'
shutil.rmtree(room, ignore_errors=True)
for i, (name, text) in enumerate(texts.items()):
    light = small.light()
    light[5:9, 5 + 9 * i:9 + 9 * i] = .3
    f = small.write(room / name / 'master.tiff', light)
    f.with_name('master.tiff.made.toml').write_text(re.sub(r'picture_sha256 = "[^"]*"', f'picture_sha256 = "{ph.fingerprint(f)}"', text), 'utf-8')
with contextlib.redirect_stdout(io.StringIO()):
    r = renders(stack(room))
for row in r.rows:
    text = texts[row.name.split('/')[0]] if row.name.split('/')[0] in texts else ''
    print(f'{row.name}\n    the record holds: {re.findall(r"""name = "(STREHL_[A-Z_]+)"\s+value = "([^"]*)""", text)}\n    renders says: '
          f'{row.switches} | cures counted: {len(row.cures)} | cleared: {row.cleared}')
