"""Lane hold-close, controls: each mutation is written into the agent, its test
rebuilt and run (it must fail), and the file restored byte for byte.

usage: python -I -B mutations.py --repo <worktree> --log <scratch log>
Prints one JSON line per mutation; exits 1 if any mutation is not caught.
"""
import argparse, json, os, subprocess, sys

FILE = os.path.join('crates', 'strehl-capture', 'src', 'hold-desktop.rs')

MUTATIONS = [
    dict(name='a failed release is not unconfirmed',
         old="        if closing.names.iter().any(|n| held.contains_key(n)) || held.values().any(|h| h.leave) {\n",
         new="        if false {\n",
         test='a_close_whose_release_fails_is_not_confirmed'),
    dict(name='confirmed once told, without the host releasing',
         old="        Told::Telling | Told::Yes => CloseState::Waiting,\n",
         new="        Told::Telling | Told::Yes => CloseState::Confirmed,\n",
         test='a_close_gives_back_a_kept_desktop_hold_and_the_host_has_it'),
    dict(name='the close does not give back',
         old="        let (limit, names) = leave(&self.shared, CLOSING, true);\n",
         new="        let (limit, names) = (Duration::from_secs(10), vec![\"Fan\".to_owned()]);\n",
         test='a_close_gives_back_a_kept_desktop_hold_and_the_host_has_it'),
    dict(name='the host told before the release (the first build)',
         old="    if !close {\n",
         new="    if true {\n",
         test='a_close_whose_release_fails_is_not_confirmed'),
    dict(name="a capture's own hold given back at a close",
         old="            .filter(|(n, h)| !h.elsewhere && (!close || standing(n) || releasing(n)))\n",
         new="            .filter(|(n, h)| !h.elsewhere && (!close || standing(n) || releasing(n) || true))\n",
         test='a_close_leaves_a_captures_own_hold_as_before'),
    # After the review: its four survivors, then H1 and H2 undone.
    dict(name='review: confirmed while the host still asks this desktop for the release',
         old="    rows_released && !asked\n",
         new="    rows_released\n",
         test='hold::tests::session'),
    dict(name='review: a row ended by a watchdog counts as the host having it',
         old="        .all(|a| a[\"state\"] == \"released\" && a[\"ended\"] != \"watchdog\");\n",
         new="        .all(|a| a[\"state\"] == \"released\");\n",
         test='hold::tests::session'),
    dict(name='review: a host that refused and was not read again counts as confirmed',
         old="                CloseState::Waiting\n            } else {\n                CloseState::Unconfirmed\n",
         new="                CloseState::Waiting\n            } else {\n                CloseState::Confirmed\n",
         test='hold::tests::session'),
    dict(name='review: the wait is only for its own holds (a release under way not waited for)',
         old="        let wait = if limit.is_zero() {\n",
         new="        let wait = if names.is_empty() {\n",
         test='hold::tests::session'),
    dict(name='H1 undone: a notice counts only releases not yet marked',
         old="            .iter_mut()\n            .map(|(name, notice)| {\n",
         new="            .iter_mut()\n            .filter(|(_, notice)| !**notice)\n            .map(|(name, notice)| {\n",
         test='hold::tests::session'),
    dict(name='H2 undone: a hold the host is releasing is not given back at a close',
         old="            .filter(|(n, h)| !h.elsewhere && (!close || standing(n) || releasing(n)))\n",
         new="            .filter(|(n, h)| !h.elsewhere && (!close || standing(n)))\n",
         test='hold::tests::session'),
    dict(name='H2 undone: a refused telling is not decided by a fresh read',
         old="                if releasing {\n                    CloseState::Waiting\n",
         new="                if false && releasing {\n                    CloseState::Waiting\n",
         test='hold::tests::session'),
    # The desktop side (app-editing.rs).
    dict(name='desktop: the close waits past its limit',
         old="        if state == S::Waiting && now < self.until {\n",
         new="        if state == S::Waiting {\n",
         file=os.path.join('crates', 'strehl-ui', 'src', 'app-editing.rs'), crate='strehl-ui',
         test='hold_close_tests'),
    dict(name='desktop: a second close does not stop the wait',
         old="        (!std::mem::replace(&mut self.done, true))\n",
         new="        (!std::mem::replace(&mut self.done, false))\n",
         file=os.path.join('crates', 'strehl-ui', 'src', 'app-editing.rs'), crate='strehl-ui',
         test='hold_close_tests'),
    dict(name='desktop: the off value turns nothing off',
         old="    value.is_some_and(|v| v.trim().eq_ignore_ascii_case(\"off\"))\n",
         new="    value.is_some_and(|v| v.trim().eq_ignore_ascii_case(\"never\"))\n",
         file=os.path.join('crates', 'strehl-ui', 'src', 'capture-client.rs'), crate='strehl-ui',
         test='hold_close_tests'),
]


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--repo', required=True)
    a.add_argument('--log', required=True)
    a.add_argument('--only', help='run only mutations whose name contains this')
    args = a.parse_args()
    env = dict(os.environ, CARGO_BUILD_JOBS='4', CARGO_INCREMENTAL='0',
               CARGO_PROFILE_DEV_DEBUG='line-tables-only', CARGO_PROFILE_TEST_DEBUG='line-tables-only')
    missed = False
    originals = {}
    with open(args.log, 'ab') as log:
        for m in MUTATIONS:
            if args.only and args.only not in m['name']:
                continue
            crate = m.get('crate', 'strehl-capture')
            path = os.path.join(args.repo, m.get('file', FILE))
            if path not in originals:
                with open(path, 'rb') as f:
                    originals[path] = f.read()
            original = originals[path]
            text = original.decode('utf-8')
            nl = '\r\n' if '\r\n' in text else '\n'
            old, new = m['old'].replace('\n', nl), m['new'].replace('\n', nl)
            assert text.count(old) == 1, m['name']
            with open(path, 'wb') as f:
                f.write(text.replace(old, new).encode('utf-8'))
            try:
                p = subprocess.run(['cargo', 'test', '--locked', '-p', crate, '--', m['test']],
                                   cwd=args.repo, env=env, capture_output=True)
            finally:
                with open(path, 'wb') as f:
                    f.write(original)
            out = p.stdout + p.stderr
            log.write(out)
            compiled = f'Compiling {crate}'.encode() in out
            test_failed = b'test result: FAILED' in out and b'FAILED' in out
            caught = p.returncode == 101 and compiled and test_failed and b'error[E' not in out
            missed |= not caught
            print(json.dumps(dict(mutation=m['name'], test=m['test'], exit=p.returncode, compiled=compiled,
                                  caught=caught)), flush=True)
    for path, original in originals.items():
        with open(path, 'rb') as f:
            assert f.read() == original, path
    sys.exit(1 if missed else 0)


if __name__ == '__main__':
    main()
