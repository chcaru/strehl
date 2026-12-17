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
         old="            .filter(|(n, h)| !h.elsewhere && (!close || standing(n)))\n",
         new="            .filter(|(n, h)| !h.elsewhere && (!close || standing(n) || true))\n",
         test='a_close_leaves_a_captures_own_hold_as_before'),
]


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--repo', required=True)
    a.add_argument('--log', required=True)
    args = a.parse_args()
    path = os.path.join(args.repo, FILE)
    with open(path, 'rb') as f:
        original = f.read()
    env = dict(os.environ, CARGO_BUILD_JOBS='4', CARGO_INCREMENTAL='0',
               CARGO_PROFILE_DEV_DEBUG='line-tables-only', CARGO_PROFILE_TEST_DEBUG='line-tables-only')
    missed = False
    with open(args.log, 'ab') as log:
        for m in MUTATIONS:
            text = original.decode('utf-8')
            nl = '\r\n' if '\r\n' in text else '\n'
            old, new = m['old'].replace('\n', nl), m['new'].replace('\n', nl)
            assert text.count(old) == 1, m['name']
            with open(path, 'wb') as f:
                f.write(text.replace(old, new).encode('utf-8'))
            try:
                p = subprocess.run(['cargo', 'test', '--locked', '-p', 'strehl-capture', '--', m['test']],
                                   cwd=args.repo, env=env, capture_output=True)
            finally:
                with open(path, 'wb') as f:
                    f.write(original)
            out = p.stdout + p.stderr
            log.write(out)
            compiled = b'Compiling strehl-capture' in out
            test_failed = b'test result: FAILED' in out and b'FAILED' in out
            caught = p.returncode == 101 and compiled and test_failed and b'error[E' not in out
            missed |= not caught
            print(json.dumps(dict(mutation=m['name'], test=m['test'], exit=p.returncode, compiled=compiled,
                                  caught=caught)), flush=True)
    with open(path, 'rb') as f:
        assert f.read() == original
    sys.exit(1 if missed else 0)


if __name__ == '__main__':
    main()
