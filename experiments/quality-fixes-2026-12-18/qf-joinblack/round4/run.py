"""Runs a script of `qf-glintrule` on round 4's arms.
    python -B run.py arms [subject ...]     every arm that the last program knows, on the card, `untied` on the processor too; off and `on` against the older program's arrays and `untied` against the reviewer's (must be 0), and must-differ. `bounded` and `room` came from the commit 40f743b20 and are gone
    python -B run.py develop|table|veils|lost|noise3 <subject>"""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import os
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import fin                                                                        # noqa: E402
from fin import *                                                                 # noqa: E402,F403

what, *args = sys.argv[1:] if pathlib.Path(sys.argv[0]).name == 'run.py' else ['']
edits = {
    'places.py': [("TONES = {'as developed': 0., 'dark': -2.5, 'bright': 2.}", "TONES = {'as developed': 0.}")],
    'veils.py': [("RULES = ('rule', 'rule, guard', 'rule, no layer')", "RULES = ('bounded', 'bounded, no layer', 'room')"), ("SHOWN = ('today', 'today, guard', *RULES, REF)", "SHOWN = tuple(NAMES) + (REF,)"),
                 ("                n['veils taken away'] += 1\n", "                n['veils taken away'] += 1\n                gone.append((x + X0, y + Y0, size, {b: '%+.0f' % u for b, u in over.items()}))\n"),
                 ("        worst[a], wrong = [], []\n", "        worst[a], wrong, gone = [], [], []\n"),
                 ("        if judged:\n", "        for p in gone:\n            print('   veil taken away at %d,%d, %d px; lighter than the sharp plane: %s' % p)\n        if judged:\n"),
                 ("exec(open(__import__('pathlib').Path(__file__).with_name('places.py'), encoding='utf-8').read()", "exec(edited('places.py')")],
    'noise3.py': [("((('today', 'rule', 'rule, no layer'), 1.), (('today, twice the noise',), 2.))", "((('today', 'rule', 'bounded', 'bounded, no layer', 'room'), 1.),)")],
    'table.py': [], 'shots.py': [], 'lost.py': [("('today', 'today, guard', 'rule', 'rule, guard', 'rule, no layer')", "tuple(NAMES)"), ("('rule', 'rule, guard')", "('rule', 'bounded')")]}


def edited(name):
    t = (fin._at / name).read_text(encoding='utf-8')
    for a, b in edits[name]:
        assert t.count(a) == 1, (name, a)
        t = t.replace(a, b)
    return t


def run(name, *argv):
    sys.argv = [str(fin._at / name), *argv]
    exec(compile(edited(name), str(fin._at / name), 'exec'), {'__name__': '__main__', '__file__': str(fin._at / name), 'edited': edited})


if what == 'arms':
    for name in args or SUBJECTS:
        (OUT / name / 'cuts').mkdir(parents=True, exist_ok=True)
        for f in [*(OLD / name / 'cuts').glob('*.npz'), OLD / name / 'glints.npz', OLD / name / 'most.npy']:
            to = OUT / name / f.relative_to(OLD / name)
            if f.exists() and not to.exists():
                os.link(f, to)
        with render.held('round4-' + name, 14):
            for a, (whose, sets) in ARMS[name].items():
                if a.startswith(('bounded', 'room')):
                    continue
                v, told = finish(name, whose[name], sets, on='card')
                to = OUT / name / (slug(a) + '.npy')
                if a.startswith('untied'):
                    to.unlink(missing_ok=True)                                  # never into a file that somebody linked
                    np.save(to, v)
                    t = np.load(THEIRS / name / (slug(a).replace('untied', 'roomy') + '.npy'), mmap_mode='r')
                    print(name, a, "against the reviewer's arm: %d of %d values differ" % ((v != t).sum(), v.size), flush=True)
                    c, _ = finish(name, whose[name], sets, tag='processor')
                    print(name, a, 'card against processor: %d of %d values differ' % ((c != v).sum(), v.size), flush=True)
                old = OLD / name / (slug(a) + '.npy')
                if old.exists():
                    t = np.load(old)
                    print(name, a, 'against the program before round 4: %d of %d values differ' % ((v != t).sum(), t.size), flush=True)
        for a, b in (('untied', 'rule'), ('untied, no layer', 'rule, no layer'), ('untied', 'bounded'), ('rule', 'today')):
            print(name, 'must differ:', a, 'against', b, (arm(name, a) != arm(name, b)).sum(), flush=True)
elif what == 'develop':
    run('places.py', 'develop', args[0])
elif what:
    run(what + '.py', *args)
