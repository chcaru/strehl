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
     'hold::tests::a_cancelled_capture_releases_and_the_journal_keeps_no_argument_or_token'),
    ('the journal carries the arguments', 'hold.rs',
     '"outcome": outcome, "on_fail": entry.on_fail,',
     '"outcome": outcome, "on_fail": entry.on_fail, "argv": entry.hold,',
     'hold::tests::a_cancelled_capture_releases_and_the_journal_keeps_no_argument_or_token'),
    ('the capture end does not release', 'worker.rs',
     '    // failed, before anything else is tidied.\n    if let Some(h) = &holds\n        && let Err(e) = h.end(&mut log)',
     '    // failed, before anything else is tidied.\n    if let Some(h) = &holds\n        && let Err(e) = Ok::<(), anyhow::Error>(()).map(|_| h)',
     'hold::tests::a_cancelled_capture_releases_and_the_journal_keeps_no_argument_or_token'),
    ('the cap never releases', 'hold.rs',
     '            a.cap_at <= now && a.entry.route != RouteKind::Ask\n        });',
     '            false && a.cap_at <= now && a.entry.route != RouteKind::Ask\n        });',
     'hold::tests::the_cap_releases_mid_capture_and_marks_the_stack_from_that_plane'),
    ('a cap release is not marked on the stack', 'hold.rs',
     'if !a.test && !a.lost && matches!(ended, Ended::Cap | Ended::ByHand) {',
     'if !a.test && !a.lost && matches!(ended, Ended::Cap | Ended::ByHand) && false {',
     'hold::tests::the_cap_releases_mid_capture_and_marks_the_stack_from_that_plane'),
    ('a failed hold with on_fail stop does not stop', 'hold.rs',
     '            if failed && entry.on_fail == OnFail::Stop {',
     '            if failed && entry.on_fail == OnFail::Stop && false {',
     'hold::tests::a_failed_hold_stops_the_capture_or_marks_it'),
    ('check reading released is ignored', 'hold.rs',
     '                        Reading::Held => {}\n                        Reading::Released => {',
     '                        Reading::Held | Reading::Released => {}\n                        #[allow(unreachable_patterns)]\n                        Reading::Released => {',
     'hold::tests::a_failed_hold_stops_the_capture_or_marks_it'),
    ('no alert after the retries', 'hold.rs',
     '                    if exhausted || force {',
     '                    if force {',
     'hold::tests::a_release_failing_five_times_is_an_alert_until_retry_succeeds'),
    ('one retry too few', 'hold.rs',
     '                        a.retries_left = a.retries_left.saturating_sub(1);',
     '                        a.retries_left = a.retries_left.saturating_sub(2);',
     'hold::tests::a_release_failing_five_times_is_an_alert_until_retry_succeeds'),
    ('the sweep ignores a dead owner', 'hold.rs',
     '        let owner_gone = lock.try_lock().is_ok();',
     '        let owner_gone = lock.try_lock().is_ok() && false;',
     'hold::tests::the_sweep_releases_a_dead_owners_hold_and_a_live_one_only_after_its_deadline'),
    ('no start-up sweep', 'hold.rs',
     '        let swept = sweep(&config.records);\n        let mut alerts',
     '        let swept: Vec<Swept> = Vec::new();\n        let mut alerts',
     'hold::tests::the_start_up_sweep_releases_what_a_previous_run_left'),
    ('a command accepts unknown fields', 'session.rs',
     '#[serde(tag = "op", rename_all = "snake_case", deny_unknown_fields)]\npub enum Command {',
     '#[serde(tag = "op", rename_all = "snake_case")]\npub enum Command {',
     'hold::tests::the_network_can_enable_reorder_and_test_but_never_change_what_runs'),
    ('an unticked ask hold counts as held', 'hold.rs',
     '                if next.confirmed.contains(&entry.name) {',
     '                if true {',
     'hold::tests::an_ask_hold_needs_its_tick_unless_scheduled_and_reminds_at_the_end'),
    ('a summary is journalled with no holds', 'hold.rs',
     '        if summary.is_empty() {\n            return Ok(());\n        }',
     '        if summary.is_empty() {\n            log.record("holds", json!({"held": true, "holds": []}))?;\n            return Ok(());\n        }',
     'hold::tests::with_no_holds_nothing_runs_and_nothing_is_journalled'),
    ('the cap is ignored by the planner', 'hold.rs',
     '                    (after < n).then(||',
     '                    (after < n && false).then(||',
     'hold::tests::the_planner_says_where_a_cap_releases_the_hold'),
    ('a desktop hold is asked of no connected desktop', 'hold.rs',
     '            None => match self.desktop_for(&entry.name) {\n                Some(d) => d,',
     '            None => match Some(String::new()) {\n                Some(d) => d,',
     'hold::tests::a_desktop_hold_is_run_by_the_desktop_and_fails_without_one'),
    ('the outlet is not put back', 'hold.rs',
     '            if !restore_on {\n                return Ok(());\n            }\n            if let Some(switch) = switch {',
     '            if !restore_on || true {\n                return Ok(());\n            }\n            if let Some(switch) = switch {',
     'hold::tests::an_outlet_hold_switches_off_and_returns_the_plug_to_how_it_was'),
    ('a program is not killed at its timeout', 'hold.rs',
     '            Ok(None) if Instant::now() >= end => {',
     '            Ok(None) if Instant::now() >= end + Duration::from_secs(3600) => {',
     'hold::tests::a_program_runs_without_a_shell_keeps_its_first_line_and_is_killed_at_its_timeout'),
    # Rework after the review of c8a.
    ('R1: the watchdog does not wait for a `hold` still running', 'hold.rs',
     '.is_some_and(|until| (record.created_boot_ms..until).contains(&now))',
     '.is_some_and(|until| false && (record.created_boot_ms..until).contains(&now))',
     'hold::tests::a_watchdog_waits_for_a_hold_that_may_still_be_running'),
    ('R1: a program is not contained (Windows job)', 'hold-sys.rs',
     'let job = win::Job::kill_on_close().and_then(|job| job.assign(&child).then_some(job));',
     'let job: Option<win::Job> = None;',
     None),
    ('R4: a hold whose release is failing is applied again', 'hold.rs',
     'let pending = self.inner.lock().unwrap().release_pending(&entry.name);',
     'let pending = false && self.inner.lock().unwrap().release_pending(&entry.name);',
     'hold::tests::a_hold_whose_release_is_failing_is_not_applied_again'),
    ('deadlines on the wall clock', 'hold.rs',
     '} else if record.deadline_boot_ms > 0 && now >= record.deadline_boot_ms {',
     '} else if unix_ms() >= record.deadline_unix_ms {',
     'hold::tests::a_wall_clock_jump_does_not_release_a_live_owners_hold'),
    ('a second helper leaves instead of standing by', 'hold.rs',
     '    while guard.try_lock().is_err() {',
     '    if guard.try_lock().is_err() {\n        return 0;\n    }\n    while false {',
     'hold::tests::a_second_watchdog_stands_by_and_takes_over'),
    ('two desktops both answer', 'hold-desktop.rs',
     'if request["desktop"].as_str().is_some_and(|d| d != shared.id) {',
     'if false && request["desktop"].as_str().is_some_and(|d| d != shared.id) {',
     'hold::tests::two_desktops_run_one_hold_once'),
    ('R2: an unreachable host is not given up', 'hold-desktop.rs',
     '} else if contact.elapsed() >= shared.config.lost_after {',
     '} else if false && contact.elapsed() >= shared.config.lost_after {',
     'hold::tests::the_desktop_releases_a_hold_its_host_no_longer_asks_for'),
    ('R2: a restarted host is not noticed', 'hold-desktop.rs',
     'h.host_restarted = true;',
     'h.host_restarted = false;',
     'hold::tests::the_desktop_releases_a_hold_its_host_no_longer_asks_for'),
    ('R2: the host does not mark a lost desktop', 'hold.rs',
     '.filter(|(_, d)| !self.desktop_fresh(d))',
     '.filter(|(_, d)| false && !self.desktop_fresh(d))',
     'hold::tests::the_desktop_releases_a_hold_its_host_no_longer_asks_for'),
    ('R3: retakes after the capture take no holds', 'worker.rs',
     '        if let Some(h) = &holds {\n            let shutter = pass',
     '        if let Some(h) = holds.as_ref().filter(|_| false) {\n            let shutter = pass',
     'worker::hold_tests::retakes_after_the_capture_take_the_holds_again'),
    ('R3: a release during a group is not marked before its record', 'worker.rs',
     '    // highlight, pass).\n    if let Some(h) = ctx.holds {',
     '    // highlight, pass).\n    if let Some(h) = ctx.holds.filter(|_| false) {',
     'worker::hold_tests::a_release_in_the_runs_tail_is_marked_before_the_next_shot'),
    ('R3: when looks at the first shutter only', 'worker.rs',
     '.chain(shutters.iter().flatten().map(|&v| Some(v)))',
     '.chain(shutters.iter().flatten().map(|&v| Some(v)).take(0))',
     'worker::hold_tests::when_is_judged_over_every_shutter_the_run_uses'),
    ('R3: the retakes after the capture do not release', 'worker.rs',
     '    // C8 step 5: release always happens, before anything else is tidied.\n    if let Some(h) = &holds\n        && let Err(e) = h.end(&mut log)',
     '    // C8 step 5: release always happens, before anything else is tidied.\n    if let Some(h) = &holds\n        && let Err(e) = Ok::<(), anyhow::Error>(()).map(|_| h)',
     'worker::hold_tests::retakes_after_the_capture_take_the_holds_again'),
    ('a replayed hold command repeats its action', 'session.rs',
     '            self.fresh_request(&request.id)?;',
     '            let _ = &request.id;',
     'session::tests::a_replayed_hold_command_is_refused'),
]


def run_test(name):
    env = dict(os.environ, CARGO_BUILD_JOBS='8')
    tail = ['--', '--exact'] if name else []
    p = subprocess.run(['cargo', 'test', '--locked', '-p', 'strehl-capture', '--lib', name] + tail,
                       capture_output=True, text=True, env=env)
    out = p.stdout + p.stderr
    return p.returncode, ('Compiling strehl-capture' in out), out


def main():
    survived = False
    only = os.environ.get('C8A_ONLY', '')
    for label, file, old, new, test in MUTATIONS:
        if only not in label or test is None:
            # `test` None: measured by the process-level scenario instead
            # (e2e-holds.py, kill the host while `hold` runs).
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
