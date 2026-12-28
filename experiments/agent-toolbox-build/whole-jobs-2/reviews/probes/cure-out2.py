"""The cure taken out and its name left: does the test that `failed only on a missing name` see it?"""
import pathlib, shutil, subprocess, sys, re, os
W, C = pathlib.Path('C:/strehl-scratch/impl/wt/tb-review-wholejobs2'), pathlib.Path('G:/strehl-work/tb-review-wholejobs2/copy')
P, A, R = 'scripts/bench/pace.py', 'scripts/bench/attend.py', 'scripts/bench/whole.py'
w, s, th = 'test_attend_waits_for_programs_that_work', 'test_attend_obeys_a_file_and_keeps_a_trace', 'test_attend_counts_for_a_job_in_a_thread_of_its_own'
M = {'beside is taken and does nothing': (P, "Idle(beside) if beside else None", "None", w),
     'only memory counts, not processor time': (P, "any(cpu - was[k][0] > .5 for k, (cpu, _) in is_.items())", "False", w),
     'the stop file is taken and does nothing': (P, "return bool(self.stop) and self.stop.exists()", "return False", s),
     'it stops a wait and not a run': (A, "if self.guest and self.guest.told() else", "if False else", s),
     'the trace is named and stays empty': (P, "if not self.trace or now - self.wrote < TRACE_S:", "if True:", s),
     'a new program of the build is not seen': (P, "set(is_) - set(was) or ", "", w),
     'its memory is not looked at': (P, "for _, gb in was.values())) >= .5:", "for _, gb in was.values())) >= 5e9:", w),
     'an unwatched thread': (P, "(g for g in _guests if me not in g.before)", "()", th)}
for name, (f, a, b, t) in list(M.items())[2:]:
    shutil.rmtree(C, ignore_errors=True)
    for d in ('scripts', 'shelf', 'studies'): shutil.copytree(W / d, C / d, ignore=shutil.ignore_patterns('__pycache__'))
    (C / 'crates/strehl-cli/src').mkdir(parents=True); shutil.copyfile(W / 'crates/strehl-cli/src/switches.toml', C / 'crates/strehl-cli/src/switches.toml')
    x = (C / f).read_text('utf-8'); assert x.count(a) == 1, (name, x.count(a)); (C / f).write_text(x.replace(a, b), 'utf-8', newline='\n')
    p = subprocess.run([sys.executable, '-B', str(C / 'scripts/test-bench-whole.py'), 'Whole.' + t], capture_output=True, text=True)
    e = [l for l in p.stderr.splitlines() if re.match(r'[\w.]*(Error|Late|Stopped)\b', l)]
    print(f'{name}: {"PASSES" if not p.returncode else "caught: " + (e or ["?"])[-1][:110]}', flush=True)
shutil.rmtree(C, ignore_errors=True)
