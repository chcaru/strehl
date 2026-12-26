"""The reviewer's round-3 measure of veils (reviews/qf-joinblack/round3/truth.py), as it stands, on round 4's arms: his script is run word for word, with three things changed round it: his folder of scratch files (R) and the author's of arrays (A) are mine, and the name 'rule, no layer', whose patches he looks at, stands for the arm asked for.
    python -B truth4.py <scarab|dragonfly> <arm> [beside]
'beside' stands where his 'round 2' stood: at the patches of <arm> it says how many of its veils are there in <beside> too, and how many of today's stay away.
Before a new arm: 'rule, no layer' must give his own counts (truth-<subject>.txt)."""
import os
import pathlib
import sys

name, arm, *beside = sys.argv[1:]
HIS = pathlib.Path(__file__).resolve().parents[2] / 'reviews/qf-joinblack/round3'
MINE, NEW = pathlib.Path('G:/strehl-work/qf-joinblack/round4/truth'), pathlib.Path('G:/strehl-work/qf-joinblack/round4/fin')
OLD, R3 = pathlib.Path('G:/strehl-work/qf-joinblack/fin'), pathlib.Path('G:/strehl-work/qf-review-joinblack/r3')
dash = lambda a: a.replace(', ', '-').replace(' ', '-')
slug = dash(arm)
R, A = (MINE / '-with-'.join(map(dash, [arm, *beside])) / n for n in 'ra')
(A / name / 'seen').mkdir(parents=True, exist_ok=True)
R.mkdir(exist_ok=True)


def link(f, to):
    if not to.exists():
        os.link(f, to)


link(R3 / 'strip1.npz', R / 'strip1.npz')
for n in ('scarab', 'dragonfly'):                                                 # his matrix is fitted on the dragonfly's shots
    (A / n).mkdir(exist_ok=True)
    link(OLD / n / 'measured.npz', A / n / 'measured.npz')
if beside:
    link(NEW / name / 'seen' / (dash(beside[0]) + '-as-developed.npy'), A / name / 'seen/round-2-as-developed.npy')
for a in ('today', 'today-layer-off', 'rule-alone', 'round-2')[:4 - len(beside)]:
    link(OLD / name / 'seen' / (a + '-as-developed.npy'), A / name / 'seen' / (a + '-as-developed.npy'))
link(NEW / name / 'seen' / (slug + '-as-developed.npy'), A / name / 'seen/rule-alone-layer-off-as-developed.npy')
lib = (HIS / 'lib3.py').read_text(encoding='utf-8')
for a, b in (("R=pathlib.Path('G:/strehl-work/qf-review-joinblack/r3')", "R=pathlib.Path(%r)" % R.as_posix()), ("A=pathlib.Path('G:/strehl-work/qf-joinblack/fin')", "A=pathlib.Path(%r)" % A.as_posix()),
             ("W=pathlib.Path('C:/strehl-scratch/impl/wt/qf-review-joinblack')", "W=pathlib.Path(%r)" % pathlib.Path(__file__).resolve().parents[4].as_posix()), ("BENCH_LANE='qf-review-joinblack'", "BENCH_LANE='qf-joinblack'"),
             ("'G:/strehl-work/qf-review-joinblack/local'", "'G:/strehl-work/qf-joinblack/local'"), ("from hold import Hold, env, memory\n", "")):
    assert lib.count(a) == 1, a
    lib = lib.replace(a, b)
import types                                                                      # noqa: E402
m = sys.modules['lib3'] = types.ModuleType('lib3')
exec(compile(lib, 'lib3', 'exec'), m.__dict__)
sys.path.insert(0, str(HIS))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[4] / 'scripts'))
from bench import render                                                          # noqa: E402
sys.argv = ['truth.py', name]
text = (HIS / 'truth.py').read_text(encoding='utf-8')
a = "        if over[a]<=12 and over['today']>25: veil"
assert text.count(a) == 1
text = text.replace(a, "        if over[a]<=12 and over['today']>25 and a=='rule, no layer': print('VEIL TAKEN AWAY at %d,%d, %d px'%(x+x0,y+y0,ar[i]))\n" + a)
with render.held('truth-' + name, 14):
    exec(compile(text, 'truth.py', 'exec'), {'__name__': '__main__'})
