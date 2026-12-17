"""Review of lane hold-close: further mutations of the agent, to find what the lane's four close
tests do not catch. Each mutation is written into hold-desktop.rs, the close tests rebuilt and run
(filter `a_close_`), and the file restored byte for byte. A mutation "survives" when every test
still passes.

usage: python -I -B mutations-review.py --repo <worktree> --log <scratch log>
Prints one JSON line per mutation. Exit 0 always (this reports; it does not gate).
"""
import argparse, json, os, subprocess, sys

FILE = os.path.join('crates', 'strehl-capture', 'src', 'hold-desktop.rs')

MUTATIONS = [
    dict(name='confirmed while the host still asks this desktop for the release',
         old="    rows_released && !asked\n",
         new="    rows_released\n"),
    dict(name='a row ended by a watchdog counts as the host having it',
         old="        .all(|a| a[\"state\"] == \"released\" && a[\"ended\"] != \"watchdog\");\n",
         new="        .all(|a| a[\"state\"] == \"released\");\n"),
    dict(name='a host that refused or could not be told counts as confirmed',
         old="        Told::Failed => CloseState::Unconfirmed,\n",
         new="        Told::Failed => CloseState::Confirmed,\n"),
    dict(name='the close also waits for nothing under way (its wait is only its own holds)',
         old="    let wait = if limit.is_zero() {\n",
         new="    let wait = if names.is_empty() {\n"),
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
    with open(args.log, 'ab') as log:
        for m in MUTATIONS:
            text = original.decode('utf-8')
            nl = '\r\n' if '\r\n' in text else '\n'
            old, new = m['old'].replace('\n', nl), m['new'].replace('\n', nl)
            assert text.count(old) == 1, m['name']
            with open(path, 'wb') as f:
                f.write(text.replace(old, new).encode('utf-8'))
            try:
                p = subprocess.run(['cargo', 'test', '--locked', '-p', 'strehl-capture', '--', 'a_close_'],
                                   cwd=args.repo, env=env, capture_output=True)
            finally:
                with open(path, 'wb') as f:
                    f.write(original)
            out = p.stdout + p.stderr
            log.write(out)
            compiled = b'Compiling strehl-capture' in out
            caught = p.returncode == 101 and compiled and b'test result: FAILED' in out and b'error[E' not in out
            survived = p.returncode == 0 and compiled and b'4 passed' in out
            print(json.dumps(dict(mutation=m['name'], exit=p.returncode, compiled=compiled, caught=caught,
                                  survived=survived)), flush=True)
    with open(path, 'rb') as f:
        assert f.read() == original


if __name__ == '__main__':
    main()
