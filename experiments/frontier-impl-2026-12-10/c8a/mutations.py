"""Controls for the C8 hold tests: break one thing, show the test that
should catch it fails, restore. Run from the worktree root.

usage: python mutations.py   (prints one JSON line per mutation; exit 1 if a
mutation survives, i.e. its test still passed)
"""
import json, os, subprocess, sys

SRC = 'crates/strehl-capture/src/'
MUTATIONS = [
    ('release does not get the token', 'hold.rs',
     'let ran = run_program(release, Some(&record.token), Some(&record.token), timeout);',
     'let ran = run_program(release, Some(""), Some(""), timeout);',
     'a_cancelled_capture_releases_and_the_journal_keeps_no_argument_or_token'),
    ('the journal carries the arguments', 'hold.rs',
     '"outcome": outcome, "on_fail": entry.on_fail,',
     '"outcome": outcome, "on_fail": entry.on_fail, "argv": entry.hold,',
     'a_cancelled_capture_releases_and_the_journal_keeps_no_argument_or_token'),
    ('the capture end does not release', 'worker.rs',
     '        && let Err(e) = h.end(&mut log)',
     '        && let Err(e) = Ok::<(), anyhow::Error>(())',
     'a_cancelled_capture_releases_and_the_journal_keeps_no_argument_or_token'),
    ('the cap never releases', 'hold.rs',
     '        if capped {\n            self.release_where(Ended::Cap',
     '        if capped && false {\n            self.release_where(Ended::Cap',
     'the_cap_releases_mid_capture_and_marks_the_stack_from_that_plane'),
    ('a cap release is not marked on the stack', 'worker.rs',
     '                h.journal_marks(ordinal + 1, &mut log)?;',
     '                let _ = h.take_marks();',
     'the_cap_releases_mid_capture_and_marks_the_stack_from_that_plane'),
    ('a failed hold with on_fail stop does not stop', 'hold.rs',
     '            if failed && entry.on_fail == OnFail::Stop {',
     '            if failed && entry.on_fail == OnFail::Stop && false {',
     'a_failed_hold_stops_the_capture_or_marks_it'),
    ('check reading released is ignored', 'hold.rs',
     '                        Reading::Held => {}\n                        Reading::Released => {',
     '                        Reading::Held | Reading::Released => {}\n                        #[allow(unreachable_patterns)]\n                        Reading::Released => {',
     'a_failed_hold_stops_the_capture_or_marks_it'),
    ('no alert after the retries', 'hold.rs',
     '                    if exhausted || force {',
     '                    if force {',
     'a_release_failing_five_times_is_an_alert_until_retry_succeeds'),
    ('one retry too few', 'hold.rs',
     '                        a.retries_left = a.retries_left.saturating_sub(1);',
     '                        a.retries_left = a.retries_left.saturating_sub(2);',
     'a_release_failing_five_times_is_an_alert_until_retry_succeeds'),
    ('the sweep ignores a dead owner', 'hold.rs',
     '        let owner_gone = lock.try_lock().is_ok();',
     '        let owner_gone = lock.try_lock().is_ok() && false;',
     'the_sweep_releases_a_dead_owners_hold_and_a_live_one_only_after_its_deadline'),
    ('no start-up sweep', 'hold.rs',
     '        let swept = sweep(&config.records);\n        let mut alerts',
     '        let swept: Vec<Swept> = Vec::new();\n        let mut alerts',
     'the_start_up_sweep_releases_what_a_previous_run_left'),
    ('a command accepts unknown fields', 'session.rs',
     '#[serde(tag = "op", rename_all = "snake_case", deny_unknown_fields)]\npub enum Command {',
     '#[serde(tag = "op", rename_all = "snake_case")]\npub enum Command {',
     'the_network_can_enable_reorder_and_test_but_never_change_what_runs'),
    ('an unticked ask hold counts as held', 'hold.rs',
     '                if next.confirmed.contains(&entry.name) {',
     '                if true {',
     'an_ask_hold_needs_its_tick_unless_scheduled_and_reminds_at_the_end'),
    ('a summary is journalled with no holds', 'hold.rs',
     '        if summary.is_empty() {\n            return Ok(());\n        }',
     '        if summary.is_empty() {\n            log.record("holds", json!({"held": true, "holds": []}))?;\n            return Ok(());\n        }',
     'with_no_holds_nothing_runs_and_nothing_is_journalled'),
    ('the cap is ignored by the planner', 'hold.rs',
     '                    (after < n).then(||',
     '                    (after < n && false).then(||',
     'the_planner_says_where_a_cap_releases_the_hold'),
    ('a desktop hold is run on the host with no desktop', 'hold.rs',
     '        if !self.desktop_connected(&entry.name) {\n            return failed(',
     '        if false {\n            return failed(',
     'a_desktop_hold_is_run_by_the_desktop_and_fails_without_one'),
    ('the outlet is not put back', 'hold.rs',
     '            if !restore_on {\n                return Ok(());\n            }\n            if let Some(switch) = switch {',
     '            if !restore_on || true {\n                return Ok(());\n            }\n            if let Some(switch) = switch {',
     'an_outlet_hold_switches_off_and_returns_the_plug_to_how_it_was'),
    ('a program is not killed at its timeout', 'hold.rs',
     '            Ok(None) if Instant::now() >= end => {',
     '            Ok(None) if Instant::now() >= end + Duration::from_secs(3600) => {',
     'a_program_runs_without_a_shell_keeps_its_first_line_and_is_killed_at_its_timeout'),
]


def run_test(name):
    env = dict(os.environ, CARGO_BUILD_JOBS='8')
    tail = ['--', '--exact'] if name else []
    p = subprocess.run(['cargo', 'test', '--locked', '-p', 'strehl-capture', '--lib', f'hold::tests::{name}'] + tail,
                       capture_output=True, text=True, env=env)
    out = p.stdout + p.stderr
    return p.returncode, ('Compiling strehl-capture' in out), out


def main():
    survived = False
    only = os.environ.get('C8A_ONLY', '')
    for label, file, old, new, test in MUTATIONS:
        if only not in label:
            continue
        path = SRC + file
        text = open(path, encoding='utf-8', newline='').read()
        nl = '\r\n' if '\r\n' in text else '\n'
        o, n = old.replace('\n', nl), new.replace('\n', nl)
        if text.count(o) != 1:
            print(json.dumps(dict(mutation=label, error='pattern not found once', count=text.count(o))), flush=True)
            survived = True
            continue
        open(path, 'w', encoding='utf-8', newline='').write(text.replace(o, n))
        try:
            code, compiled, out = run_test(test)
        finally:
            open(path, 'w', encoding='utf-8', newline='').write(text)
        caught = code != 0
        survived |= not caught
        print(json.dumps(dict(mutation=label, test=test, exit=code, rebuilt=compiled, caught=caught,
                              compile_error='error[' in out)), flush=True)
    # Restored: the suite passes again (and rebuilds).
    code, compiled, _ = run_test('')
    print(json.dumps(dict(restored_suite_exit=code, rebuilt=compiled)), flush=True)
    sys.exit(1 if survived or code != 0 else 0)


if __name__ == '__main__':
    main()
