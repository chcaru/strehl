"""Review of lane hold-close: further mutations of the agent, to find what the lane's close tests do
not catch. Each mutation is written into hold-desktop.rs, the tests matching `--filter` rebuilt and
run, and the file restored byte for byte. A mutation "survives" when every test still passes.

First pass (e58a1e8d9): `--filter a_close_` (the lane's four close tests).
Second pass (736f00f26): `--filter hold::tests::session` (the session tests, the lane's close tests
and the review's). Where the code changed, `old2`/`new2` give the same mutation on the new code.

usage: python -I -B mutations-review.py --repo <worktree> --log <scratch log> [--filter F]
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
         new="        Told::Failed => CloseState::Confirmed,\n",
         old2="        Told::Failed(at) => {\n",
         new2="        Told::Failed(_) if true => CloseState::Confirmed,\n        Told::Failed(at) => {\n"),
    dict(name='the close also waits for nothing under way (its wait is only its own holds)',
         old="    let wait = if limit.is_zero() {\n",
         new="    let wait = if names.is_empty() {\n"),
]


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--repo', required=True)
    a.add_argument('--log', required=True)
    a.add_argument('--filter', default='a_close_')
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
            if text.count(old) != 1 and 'old2' in m:
                old, new = m['old2'].replace('\n', nl), m['new2'].replace('\n', nl)
            assert text.count(old) == 1, m['name']
            with open(path, 'wb') as f:
                f.write(text.replace(old, new).encode('utf-8'))
            try:
                p = subprocess.run(['cargo', 'test', '--locked', '-p', 'strehl-capture', '--', args.filter],
                                   cwd=args.repo, env=env, capture_output=True)
            finally:
                with open(path, 'wb') as f:
                    f.write(original)
            out = p.stdout + p.stderr
            log.write(out)
            compiled = b'Compiling strehl-capture' in out
            caught = p.returncode == 101 and compiled and b'test result: FAILED' in out and b'error[E' not in out
            survived = p.returncode == 0 and compiled and b'test result: ok' in out
            failed = [l.split()[1] for l in out.decode('utf-8', 'replace').splitlines()
                      if l.startswith('test ') and l.endswith('FAILED')]
            print(json.dumps(dict(mutation=m['name'], exit=p.returncode, compiled=compiled, caught=caught,
                                  survived=survived, failed=failed)), flush=True)
    with open(path, 'rb') as f:
        assert f.read() == original


if __name__ == '__main__':
    main()
