"""The reader's own removals. Each in a copy; the test that should see it runs alone, in a job of Windows of its own, so nothing is left."""
import os, pathlib, re, shutil, subprocess, sys, time
W, C = pathlib.Path('C:/strehl-scratch/impl/wt/tb-review-wholejobs3'), pathlib.Path('G:/strehl-work/tb-review-wholejobs3/copy')
sys.path.insert(0, str(W / 'scripts/bench'))
import pace
P, A, D, I, L, R, X = ('scripts/bench/' + n + '.py' for n in ('pace', 'attend', 'render', '__init__', 'closed', 'whole', 'x'))
X = 'experiments/agent-toolbox-build/whole-jobs-2/real-fill.py'
LANES, LEAVES, STREAM, PARENT, BESIDE = ('two_lanes_that_ask_in_turn_do_not_shut_the_small_jobs_out', 'who_leaves_without_having_run_hands_no_sign_on', 'b_and_c_a_stream_of_small_jobs',
                                         'one_whose_parent_holds_a_lock_refuses_at_once', 'attend_waits_for_programs_that_work')
SHA, NAMES, FILL = 'to_know_a_file_takes_no_memory_that_counts', 'the_script_says_no_name_of_a_place_of_shots', 'the_script_for_the_one_real_fill'
M = [
 ('F1 the small jobs get no time after a row', P, 'on, pause = False, REST_S', 'on, pause = on, 0', LANES),
 ('F1 a row may be three times as long', P, '<= time.time() - _since(root) <= ROW_S:', '<= time.time() - _since(root) <= 3 * ROW_S:', LANES),
 ('F2 one that has not run hands its sign on', P, 'functools.partial(leave, ran)', 'functools.partial(leave, turned is not None)', LEAVES),
 ('F2 the next needs one look and not three', P, 'near >= NEAR and _next', 'near >= 1 and _next', LEAVES),
 ('F3 small jobs do not look at the sign', P, 'elif quiet.exists() or not free(root, ticket, turns(queue, say)):', 'elif not free(root, ticket, turns(queue, say)):', STREAM),
 ('F3 the same, and neither at the last moment', P, 'elif quiet.exists() or not free(root, ticket, turns(queue, say)):', 'elif not free(root, ticket, turns(queue, say)):', STREAM, 'if got and not quiet.exists():', 'if got:'),
 ('F4 no refusal before the ticket', P, "    _refuse_inside(root, what)\n    with _whole_turn", "    with _whole_turn", PARENT),
 ('F4 no refusal at all', P, "    _refuse_inside(root, what)\n    with _whole_turn", "    with _whole_turn", PARENT, 'parent = _refuse_inside(root, what, parents)', "parent = ''"),
 ('F5 beside= does nothing', P, 'lacks = lacks or its.idle and its.idle.works() or \'\'', "lacks = lacks or ''", BESIDE),
 ('1 a failed read is not tried again', L, 'for _ in range(30):\n        try:\n            with open(path', 'for _ in range(1):\n        try:\n            with open(path', SHA),
 ('2 a render says it by a traceback', D, '    except MemoryError as why:\n        raise Refused(str(why)) from None\n\n\n# ----', '    except ZeroDivisionError as why:\n        raise Refused(str(why)) from None\n\n\n# ----', SHA),
 ('3 a file is read whole for its hash', L, "hashlib.file_digest(f, 'sha256')", 'hashlib.sha256(f.read())', SHA),
 ('4 the folder of an ended render: one try', D, 'pace.closed.patiently(lambda: part.rename(place))', 'part.rename(place)', 'a_render_that_was_ended_keeps_its_folder_though_its_log_is_still_held'),
 ('5 the log of an ended fill: one try', I, "_closed.patiently(lambda: log.replace(store / 'last-fill.log'))", "log.replace(store / 'last-fill.log')", 'the_log_of_a_fill_that_was_ended_is_the_last_one'),
 ('6 the script masks its own stack alone', X, 'secret = places(known)', 'secret = places({k: v for k, v in known.items() if k == given.label})', NAMES),
 ('7 the script does not mask its errors', X, 'sys.stdout, sys.stderr = Labels(sys.stdout, secret), Labels(sys.stderr, secret)', 'sys.stdout = Labels(sys.stdout, secret)', NAMES),
 ('8 no line of the trace while it runs', A, "self.guest.write('runs', now)", 'pass', 'attend_obeys_a_file_and_keeps_a_trace'),
 ('9 a stop file that is there already is taken', A, 'if stop and stop.exists():', 'if False:', 'attend_obeys_a_file_and_keeps_a_trace'),
 ('10 it waits for ever behind its parent', P, 'if now - seen.setdefault(its, now) < STAYS_S:', 'if now - seen.setdefault(its, now) < 1e9:', 'a_small_job_of_the_parent_does_not_end_one_that_waits'),
 ('11 the stop file does nothing', P, 'return bool(self.stop) and self.stop.exists()', 'return False', 'attend_obeys_a_file_and_keeps_a_trace'),
 ('12 the end of a job is not waited for', P, 'for _ in range(1200):', 'for _ in range(0):', 'a_window_ended_with_all_that_it_started'),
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
