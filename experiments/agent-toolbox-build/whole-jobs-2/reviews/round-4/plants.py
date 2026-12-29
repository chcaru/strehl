"""The reader's own breakages, each in a copy of the tree, each with the test that should see it, in a job of Windows of its own. `plants.py [number ...]`"""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import os, pathlib, re, shutil, subprocess, time
W, C = pathlib.Path('C:/strehl-scratch/impl/wt/tb-review-wholejobs4'), pathlib.Path('G:/strehl-work/tb-review-wholejobs4/copy')
sys.path.insert(0, str(W / 'scripts/bench'))
import pace
P, A, D, I, L, R = ('scripts/bench/' + n + '.py' for n in ('pace', 'attend', 'render', '__init__', 'closed', 'whole'))
X, G = 'experiments/agent-toolbox-build/whole-jobs-2/real-fill.py', 'experiments/agent-toolbox-build/with-a-program.py'
w, p1, gd = (lambda t, s=s, c=c: (s, c + t) for s, c in (('whole', 'Whole.test_'), ('p1', ''), ('guards', '')))
NEVER, TWO, OWNS, AMONG, NONE = w('a_render_that_has_ended_well_is_never_deleted'), w('two_that_wait_for_one_render_do_not_make_it_twice'), w('a_render_that_stands_unread_is_taken_up_by_another_program'), w('no_folder_of_a_whole_job_lies_among_shots'), w('a_program_that_no_memory_is_left_to_start')
KEPT, MASK, QUIET, ROOM = w('what_is_kept_and_cannot_be_read_now_starts_nothing'), w('the_script_masks_a_name_that_is_written_by_numbers'), w('the_run_with_a_program_starts_no_set_while_the_pc_is_kept_quiet'), w('the_run_with_a_program_starts_no_set_without_room')
M = [
 ('1 a finished render that cannot be written up is thrown away', D, NEVER, "        except (OSError, MemoryError, ValueError, Refused) as why:\n            raise stands(part, why) from None", "        except (OSError, MemoryError, ValueError, Refused) as why:\n            shutil.rmtree(part, ignore_errors=True)\n            raise stands(part, why) from None"),
 ('2 only an error that is no want of memory keeps it', D, NEVER, "        if ended:\n            raise stands(part, why) from None", "        if ended:\n            if closed.no_room(why):\n                ended = False\n            raise stands(part, why) from None"),
 ('3 its record is written before its master was read', D, NEVER, "seen['master'] = sha(part / 'master.tiff') if good else None", "seen['master'] = closed.sha(part / 'master.tiff') if good and not closed.time.sleep(0) else None\n        (part / ENDED).unlink()"),
 ('4 the same shots are not asked for', D, OWNS, "same = its['key'] == key and its['shots'] == shots", "same = its['key'] == key"),
 ('5 no lock round the writing up', D, TWO, "with closed.alone(home() / 'work' / name, 600):", "with contextlib.nullcontext():"),
 ('6 a folder below one with shots is let through', L, AMONG, 'return next((folder for folder in (real, *real.parents)', 'return next((folder for folder in (real,)'),
 ('7 only the first of the four names is looked at', R, AMONG, "            apart(os.environ[name], name)", "            return apart(os.environ[name], name)"),
 ('8 the look comes after the folder is made', A, AMONG, "        reads.places()\n        trace = pace.closed.refuse(trace)\n        reads.apart(trace.parent, 'the folder of the trace')\n        trace.parent.mkdir(parents=True, exist_ok=True)", "        trace.parent.mkdir(parents=True, exist_ok=True)\n        reads.places()\n        trace = pace.closed.refuse(trace)\n        reads.apart(trace.parent, 'the folder of the trace')"),
 ('9 run does not look', D, AMONG, "    if stack:\n        _open(reads.places)\n", ""),
 ('10 the number 1455 is not known', L, NONE, 'NO_ROOM = 8, 14, 1450, 1455', 'NO_ROOM = 8, 14, 1450'),
 ('11 a start that has no memory leaves its job open and says it plain', P, NONE, "            raise MemoryError(closed.none_for(f'start {pathlib.Path(str(command[0])).name}')) from None", "            raise"),
 ('12 a record that is denied counts as none', D, KEPT, "        except FileNotFoundError:\n            if place.exists():", "        except (FileNotFoundError, PermissionError):\n            if 0:"),
 ('13 a note that is denied counts as none', I, KEPT, 'except (FileNotFoundError, NotADirectoryError, ValueError, TypeError):', 'except (FileNotFoundError, PermissionError, NotADirectoryError, ValueError, TypeError):'),
 ('14 no pair of numbers for what lies beyond four digits', X, MASK, "rf'|\\\\+u{two[:4]}\\\\+u{two[4:]}' if n > 65535 else ''", "''"),
 ('15 capitals are not asked for', X, MASK, 'for x in sorted({c, c.lower(), c.upper()}):', 'for x in (c,):'),
 ('16 the flag is looked at before the first set alone', G, QUIET, "    for n in names:\n        if not may_start(n, wait):", "    for n in names:\n        if not how and not may_start(n, wait):"),
 ('17 it starts after one minute of waiting', G, QUIET, "        time.sleep(5)\n    return True", "        time.sleep(5)\n        if said is not None and time.monotonic() - said > 50:\n            break\n    return True"),
 ('18 what can be promised is not asked', G, ROOM, 'if min(free, promised) < NEED_GB:', 'if free < NEED_GB:'),
 ('19 the room is looked at before the first set alone', G, ROOM, "    for n in names:\n        if not may_start(n, wait):", "    for n in names:\n        if not how and not may_start(n, wait):"),
 ('20 Started ends the program alone, and not what it started', P, p1('Stops'), "        self._api.TerminateJobObject(self._job, 1)\n        self.program.wait()", "        self.program.kill()\n        self.program.wait()\n        return"),
 ('21 the same, for one that ended by itself alone', P, p1('Stops.test_a_program_that_ends_leaves_nothing_behind'), "        self._api.TerminateJobObject(self._job, 1)\n        self.program.wait()", "        if self.program.poll() is not None:\n            return\n        self._api.TerminateJobObject(self._job, 1)\n        self.program.wait()"),
 ('22 a shortage that is over is not forgotten', P, p1('Turns.test_a_shortage_that_is_over_is_forgotten'), "                short = None                        # this one keeps its place", "                pass"),
 ('23 a job in want of memory is sent back after ten seconds', P, p1('Turns'), 'if time.time() - short > SHORT_S:', 'if time.time() - short > 10:'),
 ('24 a job in want of memory is never sent back', P, p1('Turns'), 'if time.time() - short > SHORT_S:', 'if False:'),
 ('25 a new file is tried once', L, p1('Written'), 'for _ in range(100):\n        try:\n            return do()', 'for _ in range(0):\n        try:\n            return do()'),
 ('26 the study writes into a capture folder', L, gd('Guards'), "    if folder := captured(real):\n        raise Closed(f'{path} lies in", "    if 0 and (folder := captured(real)):\n        raise Closed(f'{path} lies in"),
]
asked = sys.argv[1:]
shutil.rmtree(C, ignore_errors=True)
for d in ('scripts', 'shelf', 'studies', 'experiments/agent-toolbox-build', 'experiments/m194e-joint-pupil', 'docs/agents', 'crates/strehl-cli/src'):
    if (W / d).is_dir(): shutil.copytree(W / d, C / d, ignore=shutil.ignore_patterns('__pycache__'))
q = C / 'scripts/test-bench-whole.py'
q.write_text(q.read_text('utf-8').replace('LONG = 600 ', 'LONG = 60 '), 'utf-8', newline='\n')
q = C / 'scripts/test-bench-p1.py'
q.write_text(q.read_text('utf-8').replace('time.time() + 600', 'time.time() + 30').replace('seconds=600)', 'seconds=60)'), 'utf-8', newline='\n')
for name, f, (which, test), a, b in M:
    if asked and name.split()[0] not in asked: continue
    was = (C / f).read_text('utf-8')
    if was.count(a) != 1:
        print('PLANT DOES NOT FIT', name, was.count(a), flush=True); continue
    (C / f).write_text(was.replace(a, b), 'utf-8', newline='\n')
    log, began, end = C.parent / 'tmp/plant.log', time.time(), ''
    with open(log, 'w') as out, pace.Started([sys.executable, '-B', str(C / f'scripts/test-bench-{which}.py'), test], stdout=out, stderr=subprocess.STDOUT) as p:
        try: p.wait(420)
        except subprocess.TimeoutExpired: end = ' (it had no end)'
    said = log.read_text('utf-8', 'replace')
    e = [line for line in said.splitlines() if re.match(r'[\w.]*(Error|Late|Stopped|Inside|Refused)\b', line)]
    print(f'{"NOT CAUGHT" if p.returncode == 0 else "caught" + end:10} {name} | {test} | {time.time() - began:.0f} s | {(e or said.strip().splitlines()[-1:] or [""])[-1][:140]}', flush=True)
    (C / f).write_text(was, 'utf-8', newline='\n')
