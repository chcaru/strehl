"""python plants.py <a checkout> <an empty scratch folder> [dry | ids]: faults laid into a copy of the bench. Ten are the author's, picked by the reader; those
with an `m` are the reader's own, and run against the author's whole set, but where he has since written a test for them. Looks at the quiet flag before each."""
import os
import pathlib
import shutil
import subprocess
import sys
W, C, WANT = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]) / 'copy', sys.argv[3:]
SET = os.environ.get('PLANT_SET', 'test-bench-fills.py')      # the set that is run
FLAG = pathlib.Path('C:/strehl-scratch/impl/locks/quiet.flag')
P, R, A, I, D, F = (f'scripts/bench/{n}.py' for n in ('pace', 'whole', 'attend', '__init__', 'render', 'fills'))
M = {
    'a4b another program counts': (R, "all(its.get(k) == kind[k] for k in ('program', 'twice'))", "all(its.get(k) == kind[k] for k in ('twice',))", 'test_a4'),
    'a5 a smaller place speaks for a larger': (R, "(run['kind']['job'] != 'fill' or size(run['kind']) >= size(kind))", "True", 'test_a5'),
    'b2b no half hour': (P, "        if last and self.long() or enough > cost.room:", "        if True:", 'test_b2'),
    'b5b the guard ends nothing': (A, "if self.whole and left < pace.PROMISE_GB else", "if False else", 'test_b5_what'),
    'b6b chosen and not handed to the fill': (I, "switches | PACE | (taken.pace if taken else {}) | own, disk", "switches | PACE | own, disk", 'test_b6_b7'),
    'k9 the floor is not read at the last look': (P, "_read(flag) == sign and not watched.short() and not _work()", "_read(flag) == sign and not _work()", 'test_a_file_that_breaks'),
    'k10 the list of a lane replaces the keeper\'s': (R, "('beside.txt in the lock folder of this PC', _keepers(root, 'beside.txt', says))",
                                                      "('beside.txt in the lock folder of this PC', None if named else _keepers(root, 'beside.txt', says))", 'test_the_list_that'),
    'd1 the pace of the bench stands above the caller\'s': (I, "(taken.pace if taken else {}) | own, disk", "(taken.pace if taken else {}), disk", 'test_a_job_inside'),
    'e1e no look for the second folder': (R, "            apart(folder, 'the folder of the measured runs').mkdir", "            (apart(folder, 'the folder of the measured runs') if folder not in shared else folder).mkdir", 'test_e1_each'),
    'f12 the room': (F, "        if room < asks:", "        if False:", 'test_f2_each'),
    # the reader's own
    'm1 a half-written row is an error': (R, "                        with contextlib.suppress(ValueError, KeyError, TypeError):      # a row cut short is none", "                        with contextlib.suppress(KeyError):", ''),
    'm2 a run of another kind of stack counts': (R, "if r.get('short') is short and _akin(r, kind, True))", "if _akin(r, kind, True))", 'test_a4_shorter'),
    'm3 the variables stay when a fill fails': (F, "        yield\n    finally:\n        os.environ.clear()", "        yield\n    except ZeroDivisionError:\n        pass\n    else:\n        os.environ.clear()", 'test_f2_what'),
    'm4 a floor that is a link is taken': (R, "        if file.is_symlink() or not file.is_file():", "        if not file.is_file():", 'test_a_file'),
    'm5 `run` writes its row under the full pace': (D, "reads.kind_of('render', command[0], how | (env or {}), words)", "reads.kind_of('render', command[0], reads.FULL | (env or {}), words)", 'test_e1_each_row'),
    'm6 a fuller run says nothing of a leaner pace': (R, "and its != how and its[0] == how[0]", "and its != how and its[0] == how[0] and float(its[2]) <= float(how[2])", 'test_a4'),   # on the heads before b837d9109 the opposite was the rule
    'm15 no gap between the paces': (R, "held = lambda r: r['private_gb'] + min(0., gap(r))", "held = lambda r: r['private_gb']", 'test_a4'),
    'm16 a run that was ended counts its 2 GB less and its peak not at all': (R, ", *map(held, others)])", "])", 'test_a4'),
    'm7 the look asks for the full pace': (F, "min(pace._least(c) for c in costs)", "max(pace._least(c) for c in costs)", ''),
    'm8 the full pace after looking on': (P, "        if last and self.long() or enough > cost.room:", "        if self.long() or enough > cost.room:", ''),
    'm9 the sparing pace is offered though it asks for more': (R, "and (c.least or 0) <= (first.least or 0)))", "))", ''),
    'm10 two new windows are no fault': (F, "if (many := len(made := set(its.store.rglob('window.json')) - had)) > 1 or", "if (many := len(made := set(its.store.rglob('window.json')) - had)) > 9 or", ''),
    'm11 the keeper\'s burst is not heard': (R, "unseen = LEAST + burst()", "unseen = LEAST + BURST", ''),
    'm12 a stack that nobody measured keeps the old 8': (R, "most + unseen)", "most + 11.)", ''),
    'm13 a fill writes its row under the full pace': (I, "switches | (_pace.chosen() or cost).pace | own, (size,)", "switches | _reads.FULL | own, (size,)", 'test_e1_each_row'),
    'm14 a render writes its row under the full pace': (D, "MACHINE | cost.pace | settings_of", "MACHINE | reads.FULL | settings_of", 'test_e1_each_row'),
}
if WANT != ['dry']:
    shutil.rmtree(C, ignore_errors=True)
    for d in ('scripts', 'shelf', 'studies', 'experiments/agent-toolbox-build/whole-jobs-2'):
        if (W / d).is_dir():
            shutil.copytree(W / d, C / d, ignore=shutil.ignore_patterns('__pycache__', 'reviews'))
    (C / 'crates/strehl-cli/src').mkdir(parents=True)
    for n in ('switches.toml', 'lib.rs'):
        shutil.copyfile(W / 'crates/strehl-cli/src' / n, C / 'crates/strehl-cli/src' / n)
    q = C / 'scripts/test-bench-whole.py'
    s = q.read_text('utf-8')
    assert s.count('LONG = 600 ') == 1
    q.write_text(s.replace('LONG = 600 ', 'LONG = 60 '), 'utf-8', newline='\n')
tests = [line.split('(')[0].split()[1] for line in (W / 'scripts' / SET).read_text('utf-8').splitlines() if line.startswith('    def test_')]
RUN = pathlib.Path(__file__).resolve().with_name('run.py')
for name, (f, a, b, test) in M.items():
    if WANT and WANT != ['dry'] and name.split()[0] not in WANT:
        continue
    text, its = (W / f).read_text('utf-8'), [n for n in tests if n.startswith(test or 'test_')]
    if text.count(a) != 1 or not its:
        print('DOES NOT FIT', name, text.count(a), its)
        continue
    if WANT == ['dry']:
        print('fits', name, len(its), 'tests')
        continue
    if FLAG.exists():
        print('the quiet flag stands; stopped before', name)
        break
    (C / f).write_text(text.replace(a, b), 'utf-8', newline='\n')
    try:
        p = subprocess.run([sys.executable, '-B', str(RUN), str(C / 'scripts' / SET), *(('Fills.' if 'fills' in SET else 'Whole.') + n for n in its)], capture_output=True, text=True, encoding='utf-8',
                           errors='replace', timeout=900)
        failed = sorted({line.split('(')[0].strip() for line in p.stderr.splitlines() if line.startswith(('FAIL:', 'ERROR:'))})
        print('not caught ' if p.returncode == 0 else 'NOT RUN    ' if p.returncode == 9 else 'caught     ', name, failed[:4], flush=True)
    except subprocess.TimeoutExpired:
        print('caught (no end)', name, flush=True)
    (C / f).write_text(text, 'utf-8', newline='\n')
