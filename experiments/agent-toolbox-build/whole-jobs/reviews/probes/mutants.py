"""Each line's test against a change that must fail it. Works on a copy of the scripts, never in the worktree."""
import os, pathlib, re, shutil, subprocess, sys
W = pathlib.Path('C:/strehl-scratch/impl/wt/tb-review-whole'); C = pathlib.Path('G:/strehl-work/tb-review-whole/copy')
P, I = 'scripts/bench/pace.py', 'scripts/bench/__init__.py'
turn = "    with _whole_turn(root, who or lane(), what, cost, say, setting, ready) as turned:\n        yield turned\n"
M = {
 'a1 one lock, as a small job': (P, [(turn, "    with turn(root, who or lane(), what, cost.free, say, available, SAY_S):\n        yield True\n")], 'test_a_two_ask_at_one_moment'),
 'a2 the second does not look again': (I, [("return kept_one() or fill(room", "return fill(room"), ("ready=lambda: _changed(note) != began", "ready=None")], 'test_a_two_ask_at_one_moment'),
 'b1 other locks are not looked at': (P, [("steady = 0 if taken or lacks else", "steady = 0 if lacks else"), ("    return {lock for _, lock in got} == set(root.glob('gpu*.lock'))\n", "    return bool(got)\n"), ("        if not one:\n            return False\n", "        if not one:\n            continue\n")], 'test_b_and_c_a_stream_of_small_jobs'),
 'b2 no sign is raised': (P, [("            if stands and stands == sign:\n", "            if not lacks:\n"), ("if _all_locks(root, who, what, got) and _read(flag) == sign and not _short(cost.room, cost.free) and (one := _claim()):", "if _all_locks(root, who, what, got) and not _short(cost.room, cost.free) and (one := _claim()):")], 'test_b_and_c_a_stream_of_small_jobs'),
 'c1 small jobs do not look at the sign': (P, [("                elif not quiet.exists():\n", "                elif True:\n"), ("            elif quiet.exists() or not free(", "            elif not free("), ("                if got and not quiet.exists():", "                if got:")], 'test_b_and_c_a_stream_of_small_jobs'),
 'c2 the sign is not handed on': (P, [("        after = _next(root, say) if on else None\n", "        after = None\n")], 'test_c_none_starts_between_two_whole_jobs'),
 'd1 what a dead job left stays': (P, [("    for file in (*root.glob('gpu*.lock/owner.txt')", "    for file in () and (*root.glob('gpu*.lock/owner.txt')")], 'test_d_six_of_24_are_ended_by_force'),
 'e1 the memory is not looked at': (P, [("    (now, _), free = room(), available()\n", "    return ''\n")], 'test_e_too_little_memory'),
 'e2 no refusal': (P, [("    if cost.room > most or cost.free >", "    if False and cost.free >")], 'test_e_too_little_memory'),
 'e3 it never lets the others go': (P, [("                if now - raised > SETTLE_S:", "                if False:")], 'test_e_what_the_memory_cannot_carry_does_not_stop_the_others'),
 'f1 any sign is its own': (P, [("            if stands and stands == sign:\n", "            if stands is not None:\n"), ("if _all_locks(root, who, what, got) and _read(flag) == sign and not _short(cost.room, cost.free) and (one := _claim()):", "if _all_locks(root, who, what, got) and not _short(cost.room, cost.free) and (one := _claim()):")], 'test_f_the_keepers_sign'),
 'f2 it does not look at the sign again': (P, [("if _all_locks(root, who, what, got) and _read(flag) == sign and not _short(cost.room, cost.free) and (one := _claim()):", "if _all_locks(root, who, what, got) and not _short(cost.room, cost.free) and (one := _claim()):")], 'test_f_the_keeper_writes_over_the_sign_at_that_moment'),
 'f3 a read that shuts others out': (P, [("opener=_shared if os.name == 'nt' else None", "opener=None")], 'test_f_the_keeper_takes_his_sign_down_while_many_look_at_it'),
 'h1 its ticket lies in the queue': (P, [("    queue, flag, me = root / 'whole',", "    queue, flag, me = root / 'queue',"), ("    out, queue = [], root / 'whole'\n", "    out, queue = [], root / 'queue'\n")], 'test_one_that_waits_for_memory_keeps_no_small_job_back'),
 'h2 the first keeps all of its kind back': (P, [("for name, told in wholes(root, say) if not _short(told['room'], told['free'], more)), None)", "for name, told in wholes(root, say)), None)"), ("if near >= 2 * NEAR or near", "if near")], 'test_one_that_asks_too_much_keeps_none_of_its_kind_back'),
 'h3 no watcher': (P, [("    if str(root) in guard.done:\n", "    if True:\n")], 'test_a_window_ended_by_force_with_nobody_there_to_clear_up'),
 'h4 it does not look again at what it took': (P, [("        same = told(aside) == text\n", "        same = True\n")], 'test_what_comes_there_at_the_last_moment_is_put_back'),
 'h5 locks are told only at the end': (P, [("        got.append(one)\n    return {", "        got = [*got, one]\n    return {")], 'test_an_error_while_it_takes_the_locks'),
 'h6 no limit of time': (I, [("if time.time() - self.began > _pace.LIMIT_S else", "if False else")], 'test_a_fill_that_hangs_is_ended_and_leaves_no_half_window'),
 'h7 half windows stay': (I, [("for half in set(store.glob('*.part-*')) - halves:", "for half in ():")], 'test_a_fill_that_hangs_is_ended_and_leaves_no_half_window'),
 'h8 the watcher ends what a done program started': ('scripts/bench/render.py', [("    if not _holds(pid, born):", "    if False:")], 'test_the_watcher_ends_nothing_of_a_program_that_ended_by_itself'),
 'h9 the sign goes round': (P, [("                    leave(pause=BACK_S)\n", "                    leave(True)\n")], 'test_three_that_wait_for_a_lock_do_not_hand_the_sign_round'),
 'i1 the watcher is a child': (P, [("    subprocess.run([sys.executable, '-I', '-S', '-c', f'import subprocess, sys; n = subprocess.DEVNULL; '\n                    f'subprocess.Popen(sys.argv[1:], stdin=n, stdout=n, stderr=n, close_fds=True, **{apart!r})', sys.executable, '-B',", "    subprocess.Popen([sys.executable, '-B',")], 'test_a_window_ended_with_all_that_it_started'),
 'i2 a sign without a job stays': (P, [("    return bool(ticket) and not (file", "    return False and not (file")], 'test_a_sign_whose_job_is_over_comes_down'),
 'j1 an instant of memory is enough': (P, [("                if near >= 2 * NEAR or near >= NEAR and", "                if near >= 1 and")], 'test_an_instant_of_memory_raises_no_sign'),
 'j2 the sign stays without the memory': (P, [("                if lost >= LOST:", "                if False:")], 'test_the_sign_comes_down_when_the_memory_goes_again'),
 'j3 each running job gives 8 GB back': (P, [("    return private / 2 ** 30, used / 2 ** 30\n", "    n = len(list(root.glob('gpu*.lock')))\n    return 8. * n, 8. * n\n")], 'test_what_the_running_jobs_give_back_is_what_they_hold'),
 'j4 not asked again with the locks in hand': (P, [(" and _read(flag) == sign and not _short(cost.room, cost.free) and (one := _claim()):", " and _read(flag) == sign and (one := _claim()):")], 'test_the_memory_is_asked_once_more_with_every_lock_in_hand'),
 'j5 no margin of the caller': ('scripts/bench/whole.py', [("(SPARE if spare is None else spare)", "SPARE")], 'test_a_margin_that_the_caller_sets'),
 'k1 who has not run hands the sign on': (P, [("functools.partial(leave, ran)", "functools.partial(leave, True)")], 'test_who_leaves_without_having_run_hands_no_sign_on'),
 'k2 the pause is known to nobody else': (P, [("            file.write_text(repr(now + more), 'utf-8')\n", "            pass\n")], 'test_the_pause_outlives_the_job_that_gave_up'),
 'k3 only the oldest in reach counts': (P, [("if stands is None and not lacks and not _pause(root) else 0", "if stands is None and _next(root, say, back) == ticket.name else 0")], 'test_an_older_one_in_reach_now_and_then_keeps_none_back'),
 'k4 one that holds two counts twice': (P, [("in {written_by(lock / 'owner.txt') for lock in root.glob('gpu*.lock')} - {None}:", "in [w for w in (written_by(lock / 'owner.txt') for lock in root.glob('gpu*.lock')) if w]:")], 'test_what_the_running_jobs_give_back_is_what_they_hold'),
 'r1 a parent that holds a lock is not seen': (P, [("        if who:\n", "        if False:\n")], 'test_one_whose_parent_holds_a_lock_refuses_at_once'),
 'r1b nor one that took it by hand': (P, [("        said = who or re.search(r' pid (\\d+)\\b', text.split('\\n')[0])\n", "        said = who\n")], 'test_one_whose_parent_holds_a_lock_refuses_at_once'),
 'r2 a row of them has no end': (P, [("        if on and not 0 <=", "        if False and not 0 <=")], 'test_two_lanes_that_ask_in_turn_do_not_shut_the_small_jobs_out'),
 'r3 the promise is not watched in a fill': (I, [("if _pace.room()[0] < _pace.PROMISE_GB else", "if False else")], 'test_it_ends_itself_when_nothing_can_be_promised_any_more'),
 'r3b nor in a render': ('scripts/bench/render.py', [("elif threading.get_ident() in pace._whole and", "elif False and")], 'test_it_ends_itself_when_nothing_can_be_promised_any_more'),
 'r3c it ends small jobs too': ('scripts/bench/render.py', [("elif threading.get_ident() in pace._whole and", "elif")], 'test_it_ends_itself_when_nothing_can_be_promised_any_more'),
 'r4 a fold does not wait for the sign': (I, [("    _pace.clear(f'", "    str(f'")], 'test_what_takes_no_turn_waits_for_the_sign_too'),
 'r4b nor does a look': (P, [("        clear(f'", "        str(f'")], 'test_what_takes_no_turn_waits_for_the_sign_too'),
 'r5 the watcher reads twice': ('scripts/bench/render.py', [("            pace.give_back(lock, text)\n", "            pace.give_back(lock, pace._sure(lock / 'owner.txt'))\n")], 'test_the_watcher_of_a_dead_job_takes_nothing_of_the_living'),
 'r5b the sign too': ('scripts/bench/render.py', [("pace._take_away(locks() / 'quiet.flag', text)", "pace._take_away(locks() / 'quiet.flag', pace._sure(locks() / 'quiet.flag'))")], 'test_the_watcher_of_a_dead_job_takes_nothing_of_the_living'),
 'r6 a refused question is an end': (P, [("    except psutil.NoSuchProcess:\n        return True\n    except psutil.Error:\n        return False\n", "    except psutil.Error:\n        return True\n")], 'test_a_question_that_was_refused_ends_nobody'),
 'r7 run does not see a stack': ('scripts/bench/render.py', [("if stack else held(name, need)", "if False else held(name, need)")], 'test_a_stack_given_to_run_is_a_whole_job'),
 'r8 the name keeps nobody out': (P, [("    if it and api.WaitForSingleObject(it, 0) in (0, 0x80):", "    if it:")], 'test_two_that_forgot_the_lock_folder_do_not_run_at_once'),
 'r9 a lock above the number is not looked at': (P, [("time.monotonic(), list(root.glob('gpu*.lock'))", "time.monotonic(), [d for d in doors(root) if d.exists()]"), ("    return {lock for _, lock in got} == set(root.glob('gpu*.lock'))\n", "    return True\n")], 'test_a_lock_above_the_number_of_locks'),
 'r10 one good look is enough': (P, [("                if steady >= STEADY:\n", "                if steady >= 1:\n")], 'test_the_memory_has_to_stand_for_three_looks_before_it_starts'),
    's1 the shell is not asked for its programs': (P, [("up = p.parent() or _shell_above(p)", "up = p.parent()")], 'test_a_script_between_does_not_hide_the_parent'),
    's2 a line that ends is nobodys': (P, [("            return '?'\n", "            return ''\n")], 'test_a_script_between_does_not_hide_the_parent'),
    's3 every line that ends is not known': (P, [("if line[-1][1] > since - .1 and its(", "if its(")], 'test_a_script_between_does_not_hide_the_parent'),
    's4 no turn is written down without a lock folder': (P, [("            _whole.append(me)                       # so a render", "            pass                                    # so a render")], 'test_it_ends_itself_when_nothing_can_be_promised_any_more'),
    's5 a set takes the real name': ('scripts/test-bench-guards.py', [("D.pace.ONE = ", "_ = ")], 'test_no_test_takes_the_name_that_a_real_job_waits_for'),
 'g1 the cost only where there is a lock': (I, [("    _aloud(f'this place is new", "    if os.environ.get('BENCH_LOCKS'): _aloud(f'this place is new")], 'test_g_without_a_lock_folder'),
}
env = os.environ | {'OPENBLAS_NUM_THREADS': '1', 'OMP_NUM_THREADS': '1'}
def run(test):
    try: p = subprocess.run([sys.executable, '-B', str(C / 'scripts/test-bench-whole.py'), 'Whole.' + test], capture_output=True, text=True, env=env, timeout=240)
    except subprocess.TimeoutExpired: return 'FAILS (no end in 4 minutes)'
    last = [l for l in p.stderr.splitlines() if re.match(r'\w*(Error|Interrupt|Inside)\b', l)]
    at = re.findall(r'test-bench-whole.py", line \d+, in (test_\w+)\n\s*(.*)', p.stderr)
    return 'passes' if p.returncode == 0 else 'FAILS: ' + (last or ['?'])[-1][:70] + ' | ' + (at or [('', '?')])[-1][1][:90]
want = sys.argv[1:]
for name, (file, pairs, test) in M.items():
    t = (W / file).read_text('utf-8')
    for a, b in pairs: assert t.count(a) == 1, (name, t.count(a), a)
    assert 'def ' + test + '(' in (W / 'scripts/test-bench-whole.py').read_text('utf-8'), test
if want == ['dry']: sys.exit(f'{len(M)} mutants apply')
for name, (file, pairs, test) in M.items():
    if want and name.split()[0] not in want: continue
    shutil.rmtree(C, ignore_errors=True)
    for d in ('scripts', 'shelf', 'studies'): shutil.copytree(W / d, C / d, ignore=shutil.ignore_patterns('__pycache__'))
    (C / 'crates/strehl-cli/src').mkdir(parents=True); shutil.copyfile(W / 'crates/strehl-cli/src/switches.toml', C / 'crates/strehl-cli/src/switches.toml')
    t = (C / file).read_text('utf-8')
    for a, b in pairs:
        assert t.count(a) == 1, (name, t.count(a), a); t = t.replace(a, b)
    (C / file).write_text(t, 'utf-8', newline='\n')
    print(f'{name}: {run(test)}', flush=True)
shutil.rmtree(C, ignore_errors=True)
