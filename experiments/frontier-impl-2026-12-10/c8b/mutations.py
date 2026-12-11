"""Lane c8b controls: each mutation breaks one property; its test must fail.

    python -I mutations.py <worktree> [host|desktop|all]

Each mutation edits one file, runs the named tests (expects exit 101 and a
"Compiling" line, so the edited code was built), restores the file byte for
byte and checks it. Prints one line per mutation; exit 1 if any test did not
catch its mutation.
"""
import os, pathlib, subprocess, sys

wt = pathlib.Path(sys.argv[1])
which = sys.argv[2] if len(sys.argv) > 2 else 'all'
env = dict(os.environ, CARGO_BUILD_JOBS='8', CARGO_INCREMENTAL='0',
           CARGO_PROFILE_DEV_DEBUG='line-tables-only', CARGO_PROFILE_TEST_DEBUG='line-tables-only')
env['PATH'] = env['PATH'] + os.pathsep + os.path.join(env.get('LOCALAPPDATA', ''), 'bin', 'NASM')

HOST = ['cargo', 'test', '--locked', '-p', 'strehl-capture', '--lib', '--']
UI = ['cargo', 'test', '--locked', '-p', 'strehl-ui', '--bin', 'strehl-ui', '--']
M = [
    ('host', 'the watchdog waits for a program that died with its owner',
     'crates/strehl-capture/src/hold.rs',
     'Some(p) if sys::program_gone(p.pid, p.contained) =>', 'Some(p) if false && sys::program_gone(p.pid, p.contained) =>',
     HOST + ['hold::tests::a_hold_program_that_died']),
    ('host', 'a helper in the job raises no notice',
     'crates/strehl-capture/src/hold.rs',
     'self.inner.lock().unwrap().watchdog_in_job = start == WatchdogStart::InJob;',
     'self.inner.lock().unwrap().watchdog_in_job = start == WatchdogStart::InJob && false;',
     HOST + ['hold::tests::a_watchdog_left']),
    ('host', 'a command hold may be made in the UI',
     'crates/strehl-capture/src/hold.rs',
     'self.route != RouteKind::Command,\n            "{}: a command hold is defined only',
     'true,\n            "{}: a command hold is defined only',
     HOST + ['hold::tests::holds_made_in_the_ui']),
    ('host', 'the rig\'s own outlet may be a hold',
     'crates/strehl-capture/src/hold.rs',
     '.reserved_plugs.contains(&plug.id),', '.reserved_plugs.contains(&String::new()),',
     HOST + ['hold::tests::holds_made_in_the_ui']),
    ('host', 'a capture applies a standing hold again instead of taking it over',
     'crates/strehl-capture/src/hold.rs',
     'if let Some((held_at, settle_until, outcome)) = self.adopt(&entry.name) {',
     'if let Some((held_at, settle_until, outcome)) = None::<(u64, Option<u64>, &str)> {',
     HOST + ['hold::tests::standing_holds']),
    ('redundant', 'a cap of a standing hold marks a stack (not observable: a capture begin clears marks)',
     'crates/strehl-capture/src/hold.rs',
     'if !a.test && !a.standing && !a.lost', 'if !a.test && !a.lost',
     HOST + ['hold::tests::standing_holds']),
    ('desktop', 'the report line leaves out the marks',
     'crates/strehl-ui/src/run-events.rs',
     'for (name, plane, reason) in &self.marks {', 'for (name, plane, reason) in self.marks.iter().take(0) {',
     UI + ['run_events::tests::the_report_says']),
    ('desktop', 'a measure does not release the hold it applied',
     'crates/strehl-ui/src/capture-hold-measure.rs',
     '    fn finish(&mut self) -> Vec<Do> {\n        let mut todo = Vec::new();\n        if self.applied {',
     '    fn finish(&mut self) -> Vec<Do> {\n        let mut todo = Vec::new();\n        if self.applied && false {',
     UI + ['hold_measure::tests']),
    ('rework', 'a released phase judged against the held phase before it only',
     'crates/strehl-cli/src/stillness-phases.rs',
     'if let Some(&h) = held.iter().find(|&&h| h > r) {', 'if let Some(&h) = held.iter().find(|&&h| h > r && false) {',
     ['cargo', 'test', '--locked', '-p', 'strehl-cli', '--lib', '--', 'stillness_phases']),
    ('rework', 'the measure ends after two phases (no released phase after the held one)',
     'crates/strehl-ui/src/capture-hold-measure.rs',
     '(3.., _) => self.finish(),', '(2.., _) => self.finish(),',
     UI + ['hold_measure::tests']),
    ('fixes', 'the group record keeps its partial name (acceptance lane, defect 1)',
     'crates/strehl-ui/src/jobs.rs',
     '    publish_group_record(partial, output, cancelled)\n', '    Ok::<(), anyhow::Error>(())\n',
     UI + ['group_record']),
    ('fixes', 'a stack with no record shows nothing',
     'crates/strehl-ui/src/app-station-stack-capture.rs',
     'self.trace_missing = matches!(key, Some((_, None)));', 'self.trace_missing = false;',
     UI + ['a_stack_without_a_record']),
    ('fixes', 'a hold applied again keeps its reminder (host)',
     'crates/strehl-capture/src/hold.rs',
     '    fn forget_reminder(&self, name: &str) {\n        self.inner.lock().unwrap().reminders.retain(|n| n != name);',
     '    fn forget_reminder(&self, name: &str) {\n        let _ = name;',
     HOST + ['hold::tests::a_reminder_to_put']),
    ('fixes', 'the desktop shows a reminder for a held hold',
     'crates/strehl-ui/src/capture-holds.rs',
     'a.name == *n && matches!(a.state.as_str(), "held" | "releasing")', 'a.name == *n && false',
     UI + ['a_held_hold_shows_no_reminder']),
]

failed = False
for area, what, path, old, new, cmd in M:
    if which not in ('all', area):
        continue
    p = wt / path
    before = p.read_bytes()
    text = before.decode('utf-8')
    if text.count(old) != 1:
        print(f'SKIP {what}: pattern found {text.count(old)} times'); failed = True; continue
    p.write_bytes(text.replace(old, new).encode('utf-8'))
    try:
        r = subprocess.run(cmd, cwd=wt, env=env, capture_output=True, text=True, errors='replace')
    finally:
        p.write_bytes(before)
    assert p.read_bytes() == before
    built = 'Compiling strehl' in r.stderr
    caught = r.returncode == 101 and 'test result: FAILED' in r.stdout
    failed |= not (caught and built)
    print(f'{"CAUGHT" if caught else "MISSED"} exit {r.returncode} compiled={built}: {what}', flush=True)
sys.exit(1 if failed else 0)
