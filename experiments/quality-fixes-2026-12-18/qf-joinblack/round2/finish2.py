"""Round 2's folds of the scarab's window, and the owner's crops.
    python -B finish2.py fold <scarab|scarab-long|scarab-colour> <card|processor> <folder> [NAME=VALUE ...]      one fold under the lock, the haze rule on
    python -B finish2.py crops <folder of round 2's fold>          today, round 1 and round 2 through the owner's Develop file: crops2/<x>-<y>.png
A crop's rows: bright (as the owner develops it), the same at 3 x, dark (the light over five: the glints' own tops), the same at 3 x. Its first column is the finished picture of today: after the merge that one had a glint layer and a sharpening,
which a fold has not. Hold the three folds against each other."""
import json
import os
import pathlib
import shutil
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
what, *args = sys.argv[1:]
sys.argv = ['finish.py', 'none', 'none']
os.environ.setdefault('BENCH_PROGRAM', 'G:/strehl-work/qf-joinblack/bin/strehl-m8.exe')
src = pathlib.Path(__file__).resolve().parents[1] / 'finish.py'
__file__ = str(src)                                                                # finish.py finds its folders from this
exec(compile(src.read_text('utf-8').replace("\nfold(sys.argv[2]) if sys.argv[1] == 'fold' else crops()\n", '\n'), str(src), 'exec'))
WINDOWS['scarab-colour'] = str(G / 'judge/store/scarab-colour')
PLACES2 = [(4263, 5029), (4100, 4904), (4595, 4212), (3835, 5157), *PLACES]


def fold2(name, on, to, *more):
    from bench import render                                                       # noqa: E402
    out = G / 'folds' / to
    shutil.rmtree(out, ignore_errors=True)
    filled = json.loads((pathlib.Path(WINDOWS[name]) / 'window.json').read_text())['build']
    sets = [w for m in ('STREHL_PYRAMID_COARSE_EVIDENCE=relative-contrast', *more) for w in ('--set', m)]
    seen = render.run('fold-' + to, 14, [os.environ['BENCH_PROGRAM'], 'window', WINDOWS[name], '--on', on, '--out', str(out), '--filled-by', filled, '--camera', 'ILCE-7CR:100', *sets], env=dict(os.environ))
    print(to, 'exit', seen['exit'], 'peak commit', seen['peak_private_gb'])
    if seen['exit']:
        print((render.home() / 'log' / ('fold-%s.log' % to)).read_text('utf-8', 'replace')[-900:])


def crops2(to, half=48):
    import cv2
    from bench import look, stack
    S = stack('green-scarab')
    arms = [put(light(n)) for n in ('scarab', 'scarab-long', to)]
    dark = lambda f: (lambda p: f(p) / 5)
    looks = [look(v, at=PLACES2, size=2 * half) for v in ([S, *arms], [lambda p: np.array(p.light) / 5, *map(dark, arms)])]
    where = pathlib.Path(__file__).resolve().parent / 'crops2'
    where.mkdir(exist_ok=True)
    for k, (x, y) in enumerate(PLACES2):
        rows = []
        for sheet in looks:
            v = [np.asarray(a) for a in sheet.arrays[k]]
            v = [a if a.dtype == np.uint8 else (a / 257).round().astype(np.uint8) for a in v]
            for z in (1, 3):
                cell = [np.pad(a.repeat(z, 0).repeat(z, 1), ((0, 0), (0, 6 * half - z * 2 * half), (0, 0)), constant_values=40) for a in v]
                rows += [np.hstack([q for a in cell for q in (a, np.full((a.shape[0], 6, 3), 90, np.uint8))]), None]
        wide = rows[0].shape[1]
        cv2.imwrite(str(where / ('%d-%d.png' % (x, y))), np.vstack([np.full((6, wide, 3), 90, np.uint8) if r is None else r for r in rows])[..., ::-1], [cv2.IMWRITE_PNG_COMPRESSION, 9])


{'fold': fold2, 'crops': crops2}[what](*args)
