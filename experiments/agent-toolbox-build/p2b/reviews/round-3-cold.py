"""The page of `layer`, followed word for word by somebody who knows nothing else, on the bench's made photograph; then
its two sentences about the black ground, looked at in the developed file.

  BENCH_PROGRAM=<strehl> BENCH_HISTORY=<strehl-history> BENCH_STORE=<empty folder> STREHL_EDIT_HISTORY=on
  python round-3-cold.py <a scratch folder>
"""
import contextlib
import io
import json
import os
import shutil
import sys
from pathlib import Path

import numpy as np

WT = next((p for p in Path(__file__).resolve().parents if (p / 'scripts/bench').is_dir()), None) or Path('C:/strehl-scratch/impl/wt/tb-review-p2b')
sys.path.insert(0, str(WT / 'scripts'))
from bench import *                                                                        # noqa: E402,F403
from bench import history as bh                                                            # noqa: E402

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)


def said(f):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        try:
            got = f()
        except Exception as why:                            # noqa: BLE001
            got = f'{type(why).__name__}: {why}'
    return got, out.getvalue().strip()


print('0. The page on the bench\'s own made photograph, with no word more')
S = stack('made')
light = S.light
h, w = light.shape[:2]
y, x = np.mgrid[:h, :w]
mask = np.hypot(x - w / 2, y - h / 2) < 60
from bench.history import layer                                                            # noqa: E402


def example(S):
    skin = S.light.copy()
    skin[mask] *= 0.6
    return layer(S, skin, name='deeper skin', inside=mask, marks=['toned'], why='the shell looked grey')


print('   gives:', *said(lambda: example(S)))
print('   undo without an import:', 'undo' in globals(), '| S.history():', hasattr(S, 'history'))

print('\n1. The same on a photograph with its settings beside it, as a desktop leaves them')
mine = OUT / 'mine'
mine.mkdir()
(mine / 'strehl-keeps.json').write_text('{"format": 1, "settings_number": 2}', 'utf-8')     # since the fourth round
shutil.copy(S.master, mine / 'master.tiff')
sliders = {k: 0.0 for k in bh.SLIDERS}
(mine / 'master.strehl-edits.json').write_text(json.dumps({'version': 1, 'global': sliders, 'regions': [], 'hdr': {
    'reference_white_nits': 203.0, 'peak_nits': 1000.0, 'quality': 90, 'speed': 6}}), 'utf-8')
(Path(os.environ['BENCH_STORE']) / 'stacks.json').write_text(json.dumps({'stacks': {'mine': {
    'renders': [str(mine)], 'turn': 1, 'settings': str(mine / 'master.strehl-edits.json')}}}), 'utf-8')
S = stack('mine', author='agent r')
undo = bh.undo
print('size', S.size, 'turn', S.turn, 'settings file', getattr(S, 'settings_file', None))
done, words = said(lambda: example(S))
print('   gives:', done, '| says:', words)


def file(name, **more):
    got, words = said(lambda: develop(S, out=str(OUT / name), **more))
    note = Path(str(OUT / name) + '.made.toml')
    return got, words, note.read_text('utf-8') if note.exists() else 'no note'


got, words, note = file('at-once.tiff')
print('   the file that develop(S) writes at once:', note[-60:].strip())


def saves():
    """What an open desktop does by itself: the settings that stand go into the file beside the photograph."""
    S.settings_file.write_text(json.dumps(bh.offered(S)[0]), 'utf-8') if hasattr(S.settings_file, 'write_text') else \
        Path(S.settings_file).write_text(json.dumps(bh.offered(S)[0]), 'utf-8')


saves()
got, words, note = file('one.tiff')
print('   its file:', got, '|', words[-300:], '|', note[-80:])
import tifffile                                                                            # noqa: E402
one = tifffile.imread(OUT / 'one.tiff')
got, words, note = file('without.tiff', layers=False)
without = tifffile.imread(OUT / 'without.tiff')
print('   without it:', note[-40:], '| changed pixels', int((one != without).any(-1).sum()), 'of the mask', int(mask.sum()))
print('   a number to take it off:', getattr(done, 'lines', None))
print('   undo:', said(lambda: undo(S, step=done.lines[0])))

print('\n2. The ground, with the ground key in force')
settings, words = said(lambda: develop(S, {'ground': 'black'}, name='black'))
print('   ', settings, words[-300:])
black = said(lambda: develop(S, version='black', out=str(OUT / 'black.tiff')))
b = tifffile.imread(OUT / 'black.tiff')
dark = (b == 0).all(-1)
print('    pure black pixels in the file with ground black:', int(dark.sum()), 'of', dark.size, '| the backdrop:', settings.settings.get('backdrop') if hasattr(settings, 'settings') else None)
ys, xs = np.nonzero(dark)
print('    a place on the ground:', (xs.min(), ys.min()) if len(xs) else None)
key = {'threshold': .003, 'softness': 1.0, 'key': 'ground', 'enabled': True, 'pedestal': float(np.median(light))}
if key:
    print('    the key is kept:', said(lambda: bh.record(S, {'backdrop': key}, name='the ground is black')))
    saves()
if len(xs):
    # The largest square of pure black, by halves.
    side = 24
    good = None
    for j in range(0, h - side, 8):
        for i in range(0, w - side, 8):
            if dark[j:j + side, i:i + side].all():
                good = (i, j)
                break
        if good:
            break
    print('    a black square of 24 px at', good)
    for curve in ('before', 'after'):
        for value in (0.002, 0.02, 0.3):
            patch = np.full((side, side, 3), value, 'f4')
            done, words = said(lambda: layer(S, patch, at=good, marks=['drawn'], name=f'{curve} {value}', **{curve: 'curve'}))
            saves()
            name = f'{curve}-{value}.tiff'
            _, w2, _ = file(name)
            p = tifffile.imread(OUT / name)
            p = p if p.shape[:2] == (h, w) else np.rot90(p, S.turn)
            now = p[good[1] + 4:good[1] + side - 4, good[0] + 4:good[0] + side - 4]
            print(f'    {curve} the curve, light {value}: the ground there is {now.max() / 257:.1f} of 255 in the file | the call says: {words or "nothing"}')
            said(lambda: undo(S, step=done.lines[0]))
            saves()
    print('    after the curve, at strength 0.01:', said(lambda: layer(S, np.full((side, side, 3), .3, 'f4'), at=good, marks=['drawn'], strength=.01, after='curve'))[1] or 'nothing')
