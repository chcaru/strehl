"""qf-pcread: run the new tests with one property of the change taken out at a time, then restore the
sources byte for byte.

    python -I mutants-pcread.py WORKTREE OUTDIR TARGETDIR

Runs `cargo test -p strehl-capture --lib -- repeat_tests pcread_tests` for each.

  reading-one-try   a free-space reading without an answer ends the run (the old code).
  run-ten-seconds   a registration or a journal gives up after the start's limit, also in a run (the old code).
  one-long-try      each request may wait the client's 90 s, so one hung request is the whole call (the old code).
  room-first        a waiting reading looks at the queue's room first (the waiting state holds it shut).
  own-clock         each call has its own 180 s, not the PC's one absence.
  refusal-waits     an answer without the reading is waited on like silence.
  no-limit          a reading is asked again without end.
  checks-for-ever   a request for a check without an answer is asked again without end (the old code).
  journal-is-fault  a journal the PC did not take is a fault at the run's end (the old code).
  absence-counts    the PC's absence counts as time without a check (the old code).
  no-record         the journal does not name the absence.
  light-stays       the light kept for an uncertain exposure is never switched off (the old code).
  light-anyway      a reconnect does not keep the light.
  held-lock         the upload queue is held shut while a RAW is on its way, so an exposure waits for the PC.
  no-journal-first  a Start does not send the journal left unsent.
"""
import hashlib, os, re, subprocess, sys
WT, OUT, TARGET = sys.argv[1:4]
SRC = os.path.join(WT, 'crates', 'strehl-capture', 'src')
T, W = os.path.join(SRC, 'transfer.rs'), os.path.join(SRC, 'worker.rs')
MUTANTS = {
    'reading-one-try': [(T, "            Err(e) if unanswered(&e) => e,\n            Err(e) => return Err(e),", "            Err(e) => return Err(e),\n            #[allow(unreachable_patterns)]\n            Err(e) => e,")],
    'run-ten-seconds': [(T, "let patient = raw || self.running.load(Ordering::Relaxed);", "let patient = raw;")],
    'one-long-try': [(T, "        let steps = if patient {\n            self.limits.run_try\n", "        let steps = if patient {\n            (self.limits.raw_try.1, self.limits.raw_try.1)\n")],
    'room-first': [(T, "        let mut answer = None;\n", "        if self.unread.is_some() && !self.uploads.room()? {\n            return Ok(false);\n        }\n        let mut answer = None;\n")],
    'own-clock': [(T, "        absence.since.get_or_insert(from).elapsed()", "        absence.since.get_or_insert(from);\n        started.elapsed()")],
    'refusal-waits': [(T, "        Self::response(response)\n    }\n    /// Room on the PC", "        let value = Self::response(response)?;\n        if value[\"free_bytes\"] == 1000 {\n            serde_json::from_str::<Value>(\"\")?;\n        }\n        Ok(value)\n    }\n    /// Room on the PC")],
    'no-limit': [(T, "            absent >= limits.run || since.elapsed() >= limits.run\n        } else {\n            tries + 1", "            false && absent >= limits.run\n        } else {\n            tries + 1")],
    'checks-for-ever': [(W, "Err(e) if !wait || !dropped(&e) =>", "Err(e) if !wait || !dropped(&e) || dropped(&e) =>")],
    'journal-is-fault': [(T, "        state.error.is_some() && state.journal_unsent && state.jobs.is_empty()", "        false && state.error.is_some() && state.journal_unsent && state.jobs.is_empty()")],
    'absence-counts': [(W, "        t.elapsed().saturating_sub(absent)", "        t.elapsed().saturating_sub(absent).max(t.elapsed())")],
    'no-record': [(W, "        log.record(\n            \"pc_absence\",", "        log.record(\n            \"pc_away\",")],
    'light-stays': [(W, "                    light_off_due(rig, &s);\n", "                    let _ = light_off_due;\n")],
    'light-anyway': [(W, "                                keep_light(v);\n", "")],
    'held-lock': [(T, "                    sink.deliver_pending(&job.intent)?;\n                    let mut state = shared.0.lock().unwrap();\n", "                    let mut state = shared.0.lock().unwrap();\n                    sink.deliver_pending(&job.intent)?;\n")],
    'no-journal-first': [(T, "            recover_journal(&self.sink, &self.sink.config.state_directory)?;\n", "")],
}
def digest(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
os.makedirs(OUT, exist_ok=True)
files = [T, W]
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
            text = saved[path].decode('utf-8')
            old, new = fit(old, text), fit(new, text)
            assert text.count(old) == 1, (name, path, text.count(old))
            open(path, 'wb').write(text.replace(old, new).encode('utf-8'))
        log = os.path.join(OUT, 'mutant-%s.txt' % name)
        with open(log, 'w') as f:
            try:
                code = subprocess.call(['cargo', 'test', '--locked', '--jobs', '6', '-p', 'strehl-capture', '--lib', '--',
                                        '--test-threads', '6', 'repeat_tests', 'pcread_tests'],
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
open(os.path.join(OUT, 'mutants-pcread.txt'), 'w').write('\n'.join(report) + '\n')
print('\n'.join(report))
