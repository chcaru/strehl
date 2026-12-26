"""Two checks of the review's mends on its own made stack, rendered whole under the card's lock (the review's made2.py, its folder put on this lane's).
1. A blown ground over most of the frame: does the rule still act, and does the card write what the processor writes?
2. `colour` without the rule: the older program says nothing, the new one warns; with the rule neither does.
    python -B ground.py <older program> <new program> <the review's round2 folder> <scratch folder>"""
import pathlib
import sys

old, new, review, scratch = sys.argv[1:]
sys.path[:0] = [review, str(pathlib.Path(review).parent), str(pathlib.Path(__file__).resolve().parents[4] / 'scripts')]
import hold                                                                      # noqa: E402

hold.MINE = pathlib.Path(scratch)
import made2                                                                     # noqa: E402
from bench import render                                                         # noqa: E402

s = made2.make('ground', 31, 12)
with render.held('made ground', 14):
    made2.ready(new, s)
    for program in (old, new):
        g = {(f, k): made2.render(program, s, f, **made2.SW[k]) for f in ('off', 'on') for k in ('unset', 'rule', 'colour+rule')}
        print(pathlib.Path(program).name, 'the light is 60000 DN outside an ellipse of 250 x 200 px in a frame of 640 x 512: %.2f of it blown' % (1 - 3.14159 * 250 * 200 / 640 / 512))
        for k in ('unset', 'rule', 'colour+rule'):
            a, b = g['off', k][1], g['on', k][1]
            print('  %-12s card against processor %s, %d of %d values apart, most %.3g; against unset %d values' % (
                k, 'ALL FILES EQUAL' if g['off', k][0] == g['on', k][0] else 'DIFFERENT', (a != b).sum(), a.size, abs(a - b).max(), (b != g['on', 'unset'][1]).sum()), flush=True)
        for k in ('unset', 'colour', 'long', 'colour+rule'):
            code, said = made2.M.call(program, ['stack', str(s / 'made'), '--merge', 'pyramid', '--srgb', '--out', str(s / 'w.tiff')], s, STREHL_GPU_FOLD='on', STREHL_DECODE_THREADS='4', STREHL_READ_AHEAD_MB='2048', STREHL_PYRAMID_WORKERS='2', **made2.SW[k])
            print('  %-12s exit %d, says %s' % (k, code, [x for x in said.splitlines() if 'WARNING: STREHL_HIGHLIGHT_EDGE' in x] or 'nothing of the join'), flush=True)
