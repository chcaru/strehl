"""Session-hold round 2: controls for the new tests, and the review's three
mutations that no lane test caught. Break one thing, show that the test meant
to catch it fails (not by a compile error), restore the file byte for byte.
Run from the worktree root.

usage: python -I mutations-round2.py   (one JSON line per mutation; exit 1 if a
mutation survives, or the restored tests fail)
"""
import json, os, subprocess, sys

S = 'hold::tests::session::'
W = 'worker::hold_tests::'
MUTATIONS = [
    # The review's three (reviews/session-hold.md, "The tests").
    ('retakes that were stopped keep the holds (followup end)', 'strehl-capture', 'src/worker.rs',
     "    // Lane session-hold: retakes that completed keep the holds, as a stack.\n    if let Some(h) = &holds\n"
     "        && let Err(e) = h.end_complete(&mut log, matches!(result, Ok(true)))",
     "    // Lane session-hold: retakes that completed keep the holds, as a stack.\n    if let Some(h) = &holds\n"
     "        && let Err(e) = h.end_complete(&mut log, true)",
     W + 'retakes_that_are_stopped_give_back_the_kept_hold'),
    ('a fault after the end keeps the holds (the worker gives nothing back)', 'strehl-capture', 'src/worker.rs',
     '            if !self.done {\n                h.give_back_kept();',
     '            if false {\n                h.give_back_kept();',
     W + 'a_fault_after_a_completed_stack_gives_back_the_kept_hold_through_the_worker'),
    ('the settle raised while kept is not waited (the review patch undone)', 'strehl-capture', 'src/hold.rs',
     '        settle_until.max(Some(held_at + u64::from(entry.settle_s) * 1000))',
     '        settle_until.or(Some(held_at + u64::from(entry.settle_s) * 1000))',
     S + 'a_settle_raised_while_kept_counts_from_the_hold_on'),
    # Decision 2.
    ('a Start pressed takes nothing', 'strehl-capture', 'src/hold.rs',
     '            a.claimed = true;', '            a.claimed = false;',
     S + 'a_start_pressed_takes_the_kept_hold_through_its_warm_ups'),
    ('a Start pressed takes nothing (through the worker)', 'strehl-capture', 'src/hold.rs',
     '            a.claimed = true;', '            a.claimed = false;',
     W + 'a_start_takes_a_kept_hold_when_pressed_and_keeps_it_through_its_warm_up'),
    ('the kept time releases a hold a Start has taken', 'strehl-capture', 'src/hold.rs',
     '                && !a.claimed\n', '',
     S + 'a_start_pressed_takes_the_kept_hold_through_its_warm_ups'),
    ('a Start that ends before its holds keeps what it took', 'strehl-capture', 'src/hold.rs',
     'let work = self.take_release(Ended::CaptureEnd, |a| a.standing && a.claimed);',
     'let work = self.take_release(Ended::CaptureEnd, |a| a.standing && a.claimed && false);',
     S + 'a_start_pressed_takes_the_kept_hold_through_its_warm_ups'),
    # Decision 3.
    ('a kept hold switched off or redefined is kept to its time', 'strehl-capture', 'src/hold.rs',
     'if a.standing && a.phase == Phase::Held && a.kept_until.is_some() && !same(&a.entry) {',
     'if a.standing && a.phase == Phase::Held && a.kept_until.is_some() && !same(&a.entry) && false {',
     S + 'a_kept_hold_switched_off_removed_or_redefined_is_released_at_once'),
    # Decision 4.
    ('a Start does not wait for a release under way', 'strehl-capture', 'src/hold.rs',
     '        while let Some(name) = self.releasing_name()\n',
     '        while let Some(name) = self.releasing_name().filter(|_| false)\n',
     S + 'a_start_while_a_kept_hold_is_being_given_back_waits_then_settles_in_full'),
    # Decision 1a.
    ('a sleep notice gives nothing back', 'strehl-capture', 'src/hold-desktop.rs',
     '            let limit = leave(shared, SLEEP);',
     '            let limit = Duration::ZERO;',
     S + 'a_sleep_notice_gives_back_a_kept_desktop_hold'),
    ('a sleep notice during a capture gives nothing back', 'strehl-capture', 'src/hold-desktop.rs',
     '            let limit = leave(shared, SLEEP);',
     '            let limit = Duration::ZERO;',
     S + 'a_sleep_notice_during_a_capture_gives_back_its_hold_and_marks_the_stack'),
    ('waking does not finish an unfinished release', 'strehl-capture', 'src/hold-desktop.rs',
     '            for name in names {\n                give_back_now(shared, &name, why);\n            }\n'
     '            *shared.notice.lock().unwrap() = None;',
     '            let _ = (names, why);\n            *shared.notice.lock().unwrap() = None;',
     S + 'a_release_that_did_not_finish_before_the_sleep_is_finished_on_waking'),
    ('a session end is not held for the release', 'strehl-capture', 'src/hold-desktop.rs',
     '            let until = notice_active(shared).map_or(t, |n| n.at + n.limit);',
     '            let until = t;',
     S + 'a_session_end_waits_for_the_release_no_longer_than_its_time_limit'),
    ('a hold goes on during a notice', 'strehl-capture', 'src/hold-desktop.rs',
     '            // to sleep or ending its session, nor over one being given back.\n'
     '            if let Some(n) = notice_active(shared) {',
     '            // to sleep or ending its session, nor over one being given back.\n'
     '            if let Some(n) = notice_active(shared).filter(|_| false) {',
     S + 'a_session_end_called_off_lets_holds_go_on_again'),
    # Decision 1b.
    ('the receiver sweeps nothing', 'strehl-capture', 'src/receiver-service.rs',
     '        let swept = crate::hold::sweep(dir);',
     '        let swept: Vec<crate::hold::Swept> = { let _ = dir; Vec::new() };',
     S + 'the_receivers_sweep_releases_a_left_hold_and_never_a_living_one'),
    # Decision 5.
    ('a kept hold made here says nothing of Release now', 'strehl-capture', 'src/hold.rs',
     '            if Self::kept_row(a) {\n                bail!(\n'
     '                    "{} is held for the next stack; press Release now to give it back, then change it",',
     '            if Self::kept_row(a) && false {\n                bail!(\n'
     '                    "{} is held for the next stack; press Release now to give it back, then change it",',
     S + 'a_kept_hold_made_here_says_release_now_is_the_way_to_change_it'),
    ('the desktop says nothing of what a power cut leaves', 'strehl-ui', 'src/capture-holds.rs',
     '    if a.on_desktop {', '    if a.on_desktop && false {',
     'capture_workspace::holds::tests::a_kept_desktop_hold_says_what_remains_and_one_taken_by_a_start_says_so'),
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
        raw = open(path, 'rb').read()
        text = raw.decode('utf-8')
        nl = '\r\n' if '\r\n' in text else '\n'
        o, n = old.replace('\n', nl), new.replace('\n', nl)
        if text.count(o) != 1:
            print(json.dumps(dict(mutation=label, error='pattern not found once', count=text.count(o))), flush=True)
            survived = True
            continue
        open(path, 'wb').write(text.replace(o, n).encode('utf-8'))
        try:
            code, compiled, out = run_test(package, test)
        finally:
            open(path, 'wb').write(raw)
        caught = code != 0 and 'error[' not in out
        survived |= not caught
        print(json.dumps(dict(mutation=label, test=test, exit=code, rebuilt=compiled, caught=caught,
                              compile_error='error[' in out)), flush=True)
    for package, name in (('strehl-capture', 'hold::tests::session'), ('strehl-capture', W[:-2]),
                          ('strehl-ui', 'holds::tests')):
        code, compiled, out = run_test(package, name, exact=False)
        print(json.dumps(dict(restored=package, filter=name, exit=code, rebuilt=compiled)), flush=True)
        survived |= code != 0
    sys.exit(1 if survived else 0)


if __name__ == '__main__':
    main()
