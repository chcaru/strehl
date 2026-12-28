"""The reader's own removals. Each in a copy; the test that should see it runs alone, in a job of Windows of its own, so nothing is left."""
import os, pathlib, re, shutil, subprocess, sys, time
W, C = pathlib.Path(os.environ['FROM']), pathlib.Path('G:/strehl-work/tb-review-wholejobs3/copy2')
sys.path.insert(0, str(W / 'scripts/bench'))
import pace
P, A, D, I, L, R, X = ('scripts/bench/' + n + '.py' for n in ('pace', 'attend', 'render', '__init__', 'closed', 'whole', 'x'))
X = 'experiments/agent-toolbox-build/whole-jobs-2/real-fill.py'
LANES, LEAVES, STREAM, PARENT, BESIDE = ('two_lanes_that_ask_in_turn_do_not_shut_the_small_jobs_out', 'who_leaves_without_having_run_hands_no_sign_on', 'b_and_c_a_stream_of_small_jobs',
                                         'one_whose_parent_holds_a_lock_refuses_at_once', 'attend_waits_for_programs_that_work')
SHA, NAMES, FILL = 'to_know_a_file_takes_no_memory_that_counts', 'the_script_says_no_name_of_a_place_of_shots', 'the_script_for_the_one_real_fill'
TURN, TURNED = 'elif quiet.exists() or not free(root, ticket, turns(queue, say)):', 'elif not free(root, ticket, turns(queue, say)):'
LAST, LASTED = 'if got and not quiet.exists():', 'if got:'
M = [
 ('a the bench as it is', P, TURN, TURN, STREAM),
 ('b who has a ticket does not look at the sign', P, TURN, TURNED, STREAM, LAST, LASTED),
 ('c nobody looks at it', P, TURN, TURNED, STREAM, LAST, LASTED, 'elif not quiet.exists():\n                    ticket, told', 'elif True:\n                    ticket, told'),
]
shutil.rmtree(C, ignore_errors=True)
for d in ('scripts', 'shelf', 'studies', 'experiments/agent-toolbox-build/whole-jobs-2'):
    shutil.copytree(W / d, C / d, ignore=shutil.ignore_patterns('__pycache__'))
(C / 'crates/strehl-cli/src').mkdir(parents=True)
for n in ('switches.toml', 'lib.rs'):
    shutil.copyfile(W / 'crates/strehl-cli/src' / n, C / 'crates/strehl-cli/src' / n)
q = C / 'scripts/test-bench-whole.py'
q.write_text(q.read_text('utf-8').replace('LONG = 600 ', 'LONG = 60 '), 'utf-8', newline='\n')
for name, f, a, b, test, *more in M:
    if sys.argv[1:] and name.split()[0] not in sys.argv[1:]:
        continue
    was = (C / f).read_text('utf-8')
    now = was
    for x, y in ((a, b), *zip(more[::2], more[1::2])):
        assert now.count(x) == 1, (name, now.count(x))
        now = now.replace(x, y)
    (C / f).write_text(now, 'utf-8', newline='\n')
    log, began, end = C.parent / 'tmp/removal.log', time.time(), ''
    with open(log, 'w') as out, pace.Started([sys.executable, '-B', str(q), 'Whole.test_' + test], stdout=out, stderr=subprocess.STDOUT) as p:
        try:
            p.wait(420)
        except subprocess.TimeoutExpired:
            end = ' (it had no end)'
    said = log.read_text('utf-8', 'replace')
    e = [line for line in said.splitlines() if re.match(r'[\w.]*(Error|Late|Stopped|Inside|Refused)\b', line)]
    print(f'{"NOT CAUGHT" if p.returncode == 0 else "caught" + end:10} {name} | {time.time() - began:.0f} s | {(e or [""])[-1][:120]}', flush=True)
    (C / f).write_text(was, 'utf-8', newline='\n')
