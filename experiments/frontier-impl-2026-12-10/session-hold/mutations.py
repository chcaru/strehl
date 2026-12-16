"""Lane session-hold: controls for the tests. Break one thing, show that the
test meant to catch it fails, restore the file byte for byte. Run from the
worktree root.

usage: python -I mutations.py   (one JSON line per mutation; exit 1 if a
mutation survives, that is its test still passed, or the restored suite fails)
"""
import json, os, subprocess, sys

S = 'hold::tests::session::'
MUTATIONS = [
    ('a kept hold is never released by its time', 'strehl-capture', 'src/hold.rs',
     'if a.standing && a.phase == Phase::Held && a.kept_until.is_some_and(|t| t <= now) {',
     'if a.standing && a.phase == Phase::Held && a.kept_until.is_some_and(|t| t <= now) && false {',
     S + 'a_kept_hold_is_released_at_its_time_and_the_next_start_settles_in_full'),
    ('a stack that did not complete keeps its holds', 'strehl-capture', 'src/hold.rs',
     '        let kept = if complete {',
     '        let kept = if true {',
     S + 'a_completed_stack_keeps_its_hold_and_the_next_start_waits_no_settle'),
    ('an end that did not complete leaves an earlier kept hold', 'strehl-capture', 'src/hold.rs',
     '            self.release_where(Ended::CaptureEnd, |a| a.standing && a.kept_until.is_some());\n            Vec::new()',
     '            Vec::new()',
     S + 'a_start_that_does_not_complete_gives_back_a_kept_hold'),
    ('a hold is kept past its cap', 'strehl-capture', 'src/hold.rs',
     '            a.kept_until = Some((now + linger).min(a.cap_at));',
     '            a.kept_until = Some(now + linger);',
     S + 'the_cap_counts_from_the_first_hold_across_the_session'),
    ('a hold with no settle is kept', 'strehl-capture', 'src/hold.rs',
     '                        && a.entry.settle_s > 0\n',
     '',
     S + 'a_hold_without_settle_read_back_or_success_is_released_as_before'),
    ('a host hold with no check is kept', 'strehl-capture', 'src/hold.rs',
     'RouteKind::Command => !a.entry.check.is_empty() && a.lease.is_some(),',
     'RouteKind::Command => a.lease.is_some(),',
     S + 'a_hold_without_settle_read_back_or_success_is_released_as_before'),
    ('a kept host hold is taken over without its read-back', 'strehl-capture', 'src/hold.rs',
     '            if on {\n                return false;\n            }\n            let work = self.take_release(',
     '            if on || true {\n                return false;\n            }\n            let work = self.take_release(',
     S + 'a_kept_hold_changed_by_hand_is_held_again_with_its_settle'),
    ('a kept hold is released by its time while a Start begins', 'strehl-capture', 'src/hold.rs',
     'if inner.beginning || inner.starting || inner.standing_applying {',
     'if inner.starting || inner.standing_applying {',
     S + 'a_kept_hold_is_not_released_by_its_time_while_a_start_begins'),
    ('a stand leaves the hold kept', 'strehl-capture', 'src/hold.rs',
     '                    a.kept_until = None;\n                    a.kept_until_unix_ms = None;\n                }\n                continue;',
     '                }\n                continue;',
     S + 'a_stand_over_a_kept_hold_makes_it_a_plain_stand'),
    ('a desktop hold is kept without a check', 'strehl-capture', 'src/hold.rs',
     'if !(r.outcome == "held" && r.detail.as_deref() == Some("check")) {',
     'if r.outcome != "held" {',
     S + 'a_desktop_hold_is_kept_only_when_its_desktop_can_read_it_back'),
    ('the worker never keeps', 'strehl-capture', 'src/worker.rs',
     'for a while.\n    if let Some(h) = &holds\n        && let Err(e) = h.end_complete(&mut log, matches!(result, Ok(true)))',
     'for a while.\n    if let Some(h) = &holds\n        && let Err(e) = h.end_complete(&mut log, false)',
     S + 'stacks_in_a_row_through_the_worker_take_the_kept_hold_and_stop_releases_it'),
    ('Stop keeps the hold', 'strehl-capture', 'src/worker.rs',
     'for a while.\n    if let Some(h) = &holds\n        && let Err(e) = h.end_complete(&mut log, matches!(result, Ok(true)))',
     'for a while.\n    if let Some(h) = &holds\n        && let Err(e) = h.end_complete(&mut log, result.is_ok())',
     S + 'stacks_in_a_row_through_the_worker_take_the_kept_hold_and_stop_releases_it'),
    ('leaving Capture releases a kept hold', 'strehl-ui', 'src/capture-hold-measure.rs',
     'super::holds::View::read(s).is_some_and(|v| v.stood().next().is_some());',
     'super::holds::View::read(s).is_some_and(|v| v.standing().next().is_some());',
     'capture_workspace::station_tests::leaving_capture_releases_a_calibrations_hold_not_one_kept_for_the_next_stack'),
    ('the desktop shows a kept hold as held to its cap', 'strehl-ui', 'src/capture-holds.rs',
     '        ("held", _) if a.kept_until_unix_ms.is_some() => kept_line(a),\n',
     '',
     'capture_workspace::holds::tests::a_hold_kept_for_the_next_stack_reads_so_with_its_own_release'),
]


def run_test(package, name, exact=True):
    env = dict(os.environ, CARGO_BUILD_JOBS='8', CARGO_INCREMENTAL='0',
               CARGO_PROFILE_DEV_DEBUG='line-tables-only', CARGO_PROFILE_TEST_DEBUG='line-tables-only')
    target = ['--lib'] if package == 'strehl-capture' else ['--bin', 'strehl-ui']
    tail = ['--'] + (['--exact'] if exact else []) + [name]
    p = subprocess.run(['cargo', 'test', '--locked', '-p', package] + target + tail,
                       capture_output=True, text=True, env=env)
    out = p.stdout + p.stderr
    return p.returncode, ('Compiling ' + package) in out, out


def main():
    survived = False
    only = os.environ.get('SESSION_ONLY', '')
    for label, package, file, old, new, test in MUTATIONS:
        if only not in label:
            continue
        path = os.path.join('crates', package, file)
        text = open(path, encoding='utf-8', newline='').read()
        nl = '\r\n' if '\r\n' in text else '\n'
        o, n = old.replace('\n', nl), new.replace('\n', nl)
        if text.count(o) != 1:
            print(json.dumps(dict(mutation=label, error='pattern not found once', count=text.count(o))), flush=True)
            survived = True
            continue
        open(path, 'w', encoding='utf-8', newline='').write(text.replace(o, n))
        try:
            code, compiled, out = run_test(package, test)
        finally:
            open(path, 'w', encoding='utf-8', newline='').write(text)
        caught = code != 0 and 'error[' not in out
        survived |= not caught
        print(json.dumps(dict(mutation=label, test=test, exit=code, rebuilt=compiled, caught=caught,
                              compile_error='error[' in out)), flush=True)
    # Restored: the lane's tests pass again (rebuilt from the restored files).
    for package, name in (('strehl-capture', S[:-2]), ('strehl-ui', 'hold')):
        code, compiled, out = run_test(package, name, exact=False)
        print(json.dumps(dict(restored=package, filter=name, exit=code, rebuilt=compiled)), flush=True)
        survived |= code != 0
    sys.exit(1 if survived else 0)


if __name__ == '__main__':
    main()
