"""python mutants.py [ids|dry]: each change to a copy of the bench must break the test that is named"""
import os, pathlib, re, shutil, subprocess, sys
W, C = pathlib.Path('C:/strehl-scratch/impl/wt/tb-review-wholejobs2'), pathlib.Path('G:/strehl-work/tb-review-wholejobs2/copy')
P, R, A, I, D = (f'scripts/bench/{n}.py' for n in ('pace', 'whole', 'attend', '__init__', 'render'))
F, L, B, G, J, N, K = ('test_the_next_forecast_comes_from_what_this_stack_took', 'test_one_that_lies_still_keeps_nothing_back', 'test_one_that_takes_memory_in_bursts_keeps_it_back',
  'test_a_greedy_program_ends_the_job_and_not_itself', 'test_a_job_that_is_attended', 'test_room_and_free_memory_have_a_name_each', 'test_a_look_between_two_states_is_no_burst')
X = 'test_a_fill_and_a_render_write_down_what_they_took'
ALL = 'ALL'
ALLNEW = ['test_the_next_forecast_comes_from_what_this_stack_took', 'test_a_fill_and_a_render_write_down_what_they_took', 'test_a_kept_render_is_known_by_what_the_files_hold', 'test_what_is_changed_while_a_job_waits_is_not_kept_under_the_old_name', 'test_room_and_free_memory_have_a_name_each', 'test_one_that_lies_still_keeps_nothing_back', 'test_one_that_takes_memory_in_bursts_keeps_it_back', 'test_a_look_between_two_states_is_no_burst', 'test_a_greedy_program_ends_the_job_and_not_itself', 'test_a_job_that_is_attended', 'test_without_a_lock_folder_it_looks_on_too', 'test_a_small_job_that_ends_does_not_make_the_whole_one_wait', 'test_its_own_memory_is_no_other_program', 'test_the_small_jobs_of_the_bench_are_no_burst', 'test_it_ends_itself_when_nothing_can_be_promised_any_more']
M = {
 'f1 nothing is learned': (R, [("            folders[0].mkdir(exist_ok=True)\n", "            return\n")], X),
 'f2 the last run counts and not the greediest': (R, [("most = max(r['private_gb'] for r in good)", "most = good[-1]['private_gb']")], F),
 'f3 no margin between runs': (R, [("min(most + SPREAD, private)", "min(most, private)")], F),
 'f4 the margin goes over the table': (R, [("max(most, min(most + SPREAD, private))", "most + SPREAD")], F),
 'f5 an ended run is forgotten': (R, [("*(r['private_gb'] for r in runs)", "*()")], F),
 'f6 an ended run is a whole one': (R, [("if not r.get('ended')]", "]")], F),
 'f7 another build counts': (R, [("hexdigest()[:16], 'twice'", "hexdigest()[:0], 'twice'")], F),
 'f8 the processor counts as the card': (R, [("[str(names.get(k, '')) for k in HOW]", "[]")], F),
 'f9 a render counts as a fill': (R, [("return {'job': job,", "return {'job': 1,")], F),
 'f10 a broken row stops it': (R, [("with contextlib.suppress(ValueError, KeyError, TypeError):      # a row", "with contextlib.suppress(KeyError):      # a row")], F),
 'f11 a failed job is written down': (A, [("and (good or self.why):", "and True:")], X),
 'f12 a fill learns nothing': (I, [("_aloud, stack, cost.kind) as watch", "_aloud) as watch")], X),
 'f13 a render learns nothing': (D, [("None, label, folder, cost.kind)", "None, label)")], X),
 'n1 one name sets both': (R, [("asked('BENCH_FREE_GB') or need", "asked('BENCH_ROOM_GB') or need")], N),
 'n2 it does not say that one figure is for two things': (R, [("' if both else ''))", "' if False else ''))")], N),
 'n3 a named spare is not kept to': (R, [("least = None if room or spare is not None else", "least = None if room else")], N),
 's1 always 8 GB': (P, [("if self.long() or enough > self.cost.room:", "if enough > self.cost.room:")], L),
 's2 3 GB at once': (P, [("if self.long() or enough > self.cost.room:", "if True:")], L),
 's3 bursts count for nothing': (P, [("pull = max(0., self.fall() - WANDER_GB)", "pull = 0.")], B),
 's4 one look is a burst': (P, [("value := sorted(three)[1]", "value := three[1]")], K),
 's5 every wander counts': (P, [("self.fall() - WANDER_GB)", "self.fall())")], K),
 's6 nothing is forgotten': (P, [("            self.looks.pop(0)\n", "            break\n")], K),
 's7 more that comes free is a burst': (P, [("most = max(most, top - value)", "most = max(most, abs(top - value), value - its[0])")], K),
 's8 small jobs are a burst': (P, [("self.looks.append((now, room()[0] + more))", "self.looks.append((now, room()[0]))")], 'test_the_small_jobs_of_the_bench_are_no_burst'),
 's9 the turn does not count the small jobs': (P, [("            watched.look(back[0])\n", "            watched.look()\n")], 'test_a_small_job_that_ends_does_not_make_the_whole_one_wait'),
 'w1 the greedy one is not seen': (A, [("self.whole and left < pace.PROMISE_GB", "False")], G),
 'w2 nobody sees another program come back': (A, [("            self.back += t - self.last\n", "            pass\n")], 'test_its_own_memory_is_no_other_program'),
 'w3 its own memory counts as another program': (A, [("if left + now < self.first", "if left < self.first")], 'test_its_own_memory_is_no_other_program'),
 'a1 no end to the wait': (P, [("    if time.monotonic() > _until.get(", "    if False and time.monotonic() > _until.get(")], J),
 'a2 no end without a lock folder': (P, [("                _late(what, lacks)\n                time.sleep(1)\n            if lacks:", "                time.sleep(1)\n            if lacks:")], J),
 'a3 it does not say that nothing ran': (A, [("        if not _seen[me]:\n", "        if False:\n")], J),
 'a4 without a lock folder one look': (P, [("if not lacks or steady.long() or _short(", "if True or _short(")], 'test_without_a_lock_folder_it_looks_on_too'),
 'k1 a changed shot is answered': (D, [("old['shots'] != shots if 'shots' in old else", "False if 'shots' in old else")], 'test_a_shot_that_was_changed_is_not_answered_from_a_kept_render'),
 'k2 a change while it waits': (D, [("if now() != (key, shots):", "if False:")], 'test_what_is_changed_while_a_job_waits_is_not_kept_under_the_old_name'),
 'k3 the file of a switch': (D, [("names = reads.named(settings_of)", "names = {}")], 'test_a_kept_render_is_known_by_what_the_files_hold'),
 'x1 the guard ends a job at 2 GB': (A, [("self.whole and left < pace.PROMISE_GB", "self.whole and left < pace.PROMISE_GB - 1")], ALL),
 'x2 a second read is no kind': (R, [("'twice': twice(settings or {}),\n", "'twice': 0,\n")], ALL),
 'x3 the wait is not told': (P, [("            ran, _waited[me] = True, time.monotonic() - began\n", "            ran, _waited[me] = True, 0.\n")], ALL),
 'x4 another placement while it waits': (I, [("            return [_sha(program.read_bytes()), _sha(pathlib.Path(map).read_bytes()) if map else None, _reads.named(switches)]" if False else "return [_sha(program.read_bytes()), _sha(pathlib.Path(map).read_bytes()) if map else None, _reads.named(switches)]", "return [_sha(program.read_bytes()), 1 if map else None, _reads.named(switches)]")], ALL),
 'x5 half the time is enough': (P, [(">= WATCH_S * .98", ">= WATCH_S * .5")], ALL),
}
env = os.environ | {'OPENBLAS_NUM_THREADS': '1', 'OMP_NUM_THREADS': '1'}
def run(test):
    try: p = subprocess.run([sys.executable, '-B', str(C / 'scripts/test-bench-whole.py'), *(['Whole.' + x for x in ALLNEW] if test == ALL else ['Whole.' + test])], capture_output=True, text=True, env=env, timeout=400)
    except subprocess.TimeoutExpired: return 'FAILS (no end in 4 minutes)'
    last = [l for l in p.stderr.splitlines() if re.match(r'[\w.]*(Error|Interrupt|Inside|Expired)\b', l)]
    return 'PASSES' if p.returncode == 0 else 'FAILS: ' + (last or ['?'])[-1][:130]
want = sys.argv[1:]
for name, (file, pairs, test) in M.items():
    t = (W / file).read_text('utf-8')
    for a, b in pairs: assert t.count(a) == 1, (name, t.count(a), a)
    assert test == ALL or 'def ' + test + '(' in (W / 'scripts/test-bench-whole.py').read_text('utf-8'), test
if want == ['dry']: sys.exit(f'{len(M)} mutants apply')
for name, (file, pairs, test) in M.items():
    if want and name.split()[0] not in want: continue
    shutil.rmtree(C, ignore_errors=True)
    for d in ('scripts', 'shelf', 'studies'): shutil.copytree(W / d, C / d, ignore=shutil.ignore_patterns('__pycache__'))
    (C / 'crates/strehl-cli/src').mkdir(parents=True); shutil.copyfile(W / 'crates/strehl-cli/src/switches.toml', C / 'crates/strehl-cli/src/switches.toml')
    if (W / 'crates/strehl-cli/src/lib.rs').is_file(): shutil.copyfile(W / 'crates/strehl-cli/src/lib.rs', C / 'crates/strehl-cli/src/lib.rs')
    t = (C / file).read_text('utf-8')
    for a, b in pairs: t = t.replace(a, b)
    (C / file).write_text(t, 'utf-8', newline='\n')
    print(f'{name}: {run(test)}', flush=True)
shutil.rmtree(C, ignore_errors=True)
