"""qf-cameraoff: run the new tests with one property of the change taken out at a time, then restore the
sources byte for byte.

    python -I mutants-cameraoff.py WORKTREE OUTDIR TARGETDIR [NAME ...]

Runs `cargo test -p strehl-capture --lib -- cameraoff_tests plugretry_tests review2_worker_tests
review3_worker_tests` for each (the third review's tests that wait on the PC are skipped).

  no-timer          a camera left on after a fault stays on (the old code).
  waits-for-pc      standby waits for the RAWs to reach the PC (the old code).
  old-session       standby is asked in the session whose group failed (the old code).
  no-floor          the time is not kept above the capture timeout.
  no-second-time    a refused standby is cut at once.
  never-cut         a camera that keeps refusing is given its time again without end.
  ninety-seconds    a standby counts for 90 s only (the old code).
  memory-for-ever   a camera seen on USB again still counts as in standby.
  let-go-first      a reconnect lets the connection go before it knows that the PC answers (the old code).
  time-goes-on      a reconnect that fails does not begin a new time.
  no-lens           a reconnect that switched the camera on leaves its lens parked (the old code).
  button-refused    the button waits for the PC and the old session (the old code).
  refused-end       a completed run whose camera refused its switch-off leaves it on (the old code).
  unmanaged         the time runs without managed power.
  cut-forgotten     a cut without standby that the plug did not answer is not made later.
  stays-off         a reconnect does not switch on what the host switched off, managed power taken off meanwhile.
  loss-unsaid       the words after a cut without standby do not name the frames lost (the old code).
  other-ends        another device at the plug's address ends the debt (N2 of the review).
  run-drops         a run drops the debts with its command (N3 of the review).
  run-never-drops   a run that switches the light keeps the older debt.
  quiet-disconnect  a disconnect drops an owed cut without a word.
  no-words          the state gives the failure alone (the old code).
  refusal-forgotten D1: an owed cut that is refused begins no time (the old code, camera not connected).
  button-forgotten  D1: a button the plug refused begins no time (the old code).
  managed-only      D1: without managed power the button is not carried on.
  plan-off-ignored  managed power switched off does not take the time back.
  disconnect-ends   D2: a disconnect ends the time (the old code).
  disconnect-anew   D2: a disconnect begins the time again.
  debt-forgotten    D2: a disconnect that drops an owed cut begins no time (the old code).
  raws-unsaid       D2: RAWs held are not said without a failure (the old code).
  raws-unsaid-bare  D2: the same on a rig without plugs.
  words-stay-off    D3: words about a camera that is on stay when it is off (the old code).
  words-stay-on     D3: they stay after a connect (the old code).
  switching-stays   D3: a switch-off without a failure is not said (the old code).
  by-hand-unseen    D3: a camera switched off by hand is still said to be on.
  hand-asked        D3: a cut made late leaves "do it by hand" in the failure (the old code).
  first-exposure    a run does not take the camera's debt (the third review's variant).
"""
import hashlib, os, re, subprocess, sys
WT, OUT, TARGET = sys.argv[1:4]
SRC = os.path.join(WT, 'crates', 'strehl-capture', 'src')
T, W, S = (os.path.join(SRC, f) for f in ('transfer.rs', 'worker.rs', 'session.rs'))
MUTANTS = {
    'no-timer': [(W, "                    camera_off_due(rig, &mut camera, &s);\n", "                    let _ = camera_off_due;\n")],
    'waits-for-pc': [(T, "        let _ = self.uploads.finish();\n        standby(", "        self.uploads.finish()?;\n        standby(")],
    'old-session': [(T, "            if anew {\n", "            if false && anew {\n"), (W, "            let anew = s.lock().unwrap().exposure_uncertain;\n", "            let anew = false;\n")],
    'no-floor': [(W, "                v.camera_off_after.max(timeout)\n", "                v.camera_off_after\n")],
    'no-second-time': [(W, "            Err(e) if off.refused.is_none() => {", "            Err(e) if false && off.refused.is_none() => {")],
    'never-cut': [(W, "            Err(e) if off.refused.is_none() => {", "            Err(e) if true || off.refused.is_none() => {")],
    'ninety-seconds': [(W, "        v.standby_kept\n            || v.standby_at", "        false\n            || v.standby_at")],
    'memory-for-ever': [(W, "                    standby_over(rig, &s);\n", "                    let _ = standby_over;\n")],
    'let-go-first': [(W, "                                opened.before_reconnect()?;\n", "")],
    'time-goes-on': [(W, "    if takes || drops && v.failure.is_none() {\n        v.camera_off = None;\n", "    if takes || drops && v.failure.is_none() {\n")],
    'no-lens': [(W, "                                restore_lens(c.as_mut(), &s);\n                            }\n                            control.store(RUN", "                                let _ = c;\n                            }\n                            control.store(RUN")],
    'button-refused': [(W, "switch_camera_off_with(rig, camera, s, policy, suspect)", "switch_camera_off_with(rig, camera, s, policy, false)")],
    'refused-end': [(W, "                v.camera_refused_off = v.owed_off[Outlet::Camera as usize].is_none()\n", "                v.camera_refused_off = false\n")],
    'unmanaged': [(W, "(v.manage_power && v.failure.is_some() || v.camera_refused_off)", "(v.failure.is_some() || v.camera_refused_off)")],
    'refusal-forgotten': [(W, "                    v.camera_refused_off = true;\n                    say_camera_on(", "                    say_camera_on(")],
    'button-forgotten': [(W, "                                            v.camera_refused_off = true;\n", "")],
    'managed-only': [(W, "(v.manage_power && v.failure.is_some() || v.camera_refused_off)", "v.manage_power && (v.failure.is_some() || v.camera_refused_off)")],
    'plan-off-ignored': [(W, "            | Action::PowerPlan(false)\n            | Action::Power {", "            | Action::Power {")],
    'disconnect-ends': [(W, "    if matches!(action, Action::Disconnect) {\n", "    if matches!(action, Action::Disconnect) {\n        v.camera_off = None;\n        v.camera_refused_off = false;\n        return;\n    }\n    if false {\n")],
    'disconnect-anew': [(W, "            off.refused = None;\n        }\n        return;\n", "            off.refused = None;\n        }\n        v.camera_off = None;\n        return;\n")],
    'debt-forgotten': [(W, "            || v.manage_power && v.failure.is_some()\n            || v.owed_off[Outlet::Camera as usize].is_some();\n", "            || v.manage_power && v.failure.is_some();\n")],
    'raws-unsaid': [(S, "standing_words(&s, true, held)", "standing_words(&s, true, 0)")],
    'raws-unsaid-bare': [(S, "standing_words(&s, false, held)", "standing_words(&s, false, 0)")],
    'words-stay-off': [(W, "        } else {\n            camera_on_over(&mut v);\n        }\n        v.holds.clone()", "        }\n        v.holds.clone()")],
    'words-stay-on': [(W, "        camera_on_over(v);\n        v.failure = None;\n", "        v.failure = None;\n")],
    'switching-stays': [(W, "            v.message = format!(\"Strehl switched the camera off.{how}\");\n            return;\n", "            return;\n"), (W, "        if v.message == SWITCHING_OFF {\n", "        if false && v.message == SWITCHING_OFF {\n")],
    'by-hand-unseen': [(W, "        if by_hand {\n", "        if false && by_hand {\n")],
    'hand-asked': [(W, "        off_after_all(s, NotAnswering::PowerCut);\n", "")],
    'first-exposure': [(W, '    c.set_next_focus(next);\n    run_takes(s, Outlet::Camera);\n    {\n', '    c.set_next_focus(next);\n    {\n')],
    'cut-forgotten': [(W, "    if cut_decided {\n", "    if false && cut_decided {\n")],
    'stays-off': [(W, "                                    || before.switched_off\n", "")],
    'loss-unsaid': [(W, "            words.push_str(FRAMES_LOST);\n", "")],
    'other-ends': [(W, "                Err(e) if crate::power::unreached(e) => {", "                Err(e) if crate::power::unanswered(e) => {")],
    'run-drops': [(W, "        Action::Capture { .. } | Action::Scheduled { .. } | Action::Followup { .. } => {\n            (false, false)\n", "        Action::Capture { .. } | Action::Scheduled { .. } | Action::Followup { .. } => {\n            (true, true)\n")],
    'run-never-drops': [(W, "    rig.set(Outlet::Light, true)?;\n    run_takes(s, Outlet::Light);\n", "    rig.set(Outlet::Light, true)?;\n")],
    'quiet-disconnect': [(W, "                                if owed_cut {\n", "                                if false && owed_cut {\n")],
    'no-words': [(S, "            let mut words = vec![reason.trim_end().to_owned()];\n            words.extend(", "            let mut words = vec![reason.trim_end().to_owned()];\n            drop::<Vec<String>>(")],
}
def digest(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
os.makedirs(OUT, exist_ok=True)
files = [T, W, S]
before = {f: digest(f) for f in files}
saved = {f: open(f, 'rb').read() for f in files}
report = []
env = dict(os.environ, CARGO_TARGET_DIR=TARGET, CARGO_INCREMENTAL='0', RUSTFLAGS='')
env.pop('RUSTFLAGS')
only = sys.argv[4:]
def fit(s, text):
    return s.replace('\n', '\r\n') if '\r\n' in text else s
try:
    for name, edits in MUTANTS.items():
        if only and name not in only: continue
        for path, old, new in edits:
            text = open(path, 'rb').read().decode('utf-8')
            old, new = fit(old, text), fit(new, text)
            assert text.count(old) == 1, (name, path, text.count(old))
            open(path, 'wb').write(text.replace(old, new).encode('utf-8'))
        log = os.path.join(OUT, 'mutant-%s.txt' % name)
        with open(log, 'w') as f:
            try:
                code = subprocess.call(['cargo', 'test', '--locked', '--jobs', '6', '-p', 'strehl-capture', '--lib', '--',
                                        '--test-threads', '6', 'cameraoff_tests', 'plugretry_tests', 'review2_worker_tests',
                                        'review3_worker_tests', '--skip', 'a_pc_that', '--skip', 'last_checks',
                                        '--skip', 'reconnect_at_the_moment'],
                                       cwd=WT, stdout=f, stderr=subprocess.STDOUT, env=env)
            finally:
                for path in files: open(path, 'wb').write(saved[path])
        text = open(log, encoding='utf-8', errors='replace').read()
        failed = sorted(set(re.findall(r'^test (\S+) \.\.\. FAILED', text, re.M)))
        summary = re.findall(r'^test result: .*$', text, re.M)
        report.append('%s exit=%d compiled=%s %s' % (name, code, 'Compiling strehl-capture' in text, summary[-1] if summary else 'NO RESULT'))
        report.extend('    FAILED ' + t for t in failed)
finally:
    for path in files: open(path, 'wb').write(saved[path])
report.append('restored byte for byte: %s' % (before == {f: digest(f) for f in files}))
open(os.path.join(OUT, 'mutants-cameraoff.txt'), 'w').write('\n'.join(report) + '\n')
print('\n'.join(report))
