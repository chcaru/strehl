"""Lane hold-close, after the review: the new agent tests on the agent of an
earlier commit (default 2fd6b0141, the reviewed code), failing first. That
commit's `hold-desktop.rs` is written in, with only the test reader the new
tests call added (its "releasing" read is false: that commit had none); the
session tests are run; the file is restored byte for byte.

usage: python -I -B failing-first.py --repo <worktree> --log <scratch log> [--commit C]
Prints one JSON line per test; exits 0 when it ran.
"""
import argparse, json, os, re, subprocess, sys

FILE = 'crates/strehl-capture/src/hold-desktop.rs'
SHIM = '''
#[cfg(test)]
pub(crate) fn host_reads_for_test(state: &Value, id: &str, name: &str) -> (bool, bool, bool) {
    (
        host_has_released(state, id, name),
        host_shows_standing(state, id, name),
        false,
    )
}
'''


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--repo', required=True)
    a.add_argument('--log', required=True)
    a.add_argument('--commit', default='2fd6b0141')
    args = a.parse_args()
    path = os.path.join(args.repo, *FILE.split('/'))
    with open(path, 'rb') as f:
        original = f.read()
    old = subprocess.run(['git', 'show', f'{args.commit}:{FILE}'], cwd=args.repo, capture_output=True,
                         check=True).stdout
    env = dict(os.environ, CARGO_BUILD_JOBS='4', CARGO_INCREMENTAL='0',
               CARGO_PROFILE_DEV_DEBUG='line-tables-only', CARGO_PROFILE_TEST_DEBUG='line-tables-only')
    try:
        with open(path, 'wb') as f:
            f.write(old + SHIM.encode('utf-8'))
        p = subprocess.run(['cargo', 'test', '--locked', '-p', 'strehl-capture', '--', 'hold::tests::session'],
                           cwd=args.repo, env=env, capture_output=True)
    finally:
        with open(path, 'wb') as f:
            f.write(original)
    with open(path, 'rb') as f:
        assert f.read() == original
    out = (p.stdout + p.stderr).decode('utf-8', 'replace')
    with open(args.log, 'w', encoding='utf-8') as f:
        f.write(out)
    print(json.dumps(dict(commit=args.commit, exit=p.returncode,
                          compiled='Compiling strehl-capture' in out,
                          summary=re.findall(r'test result: .*', out)[:1])))
    for name, result in re.findall(r'^test (hold::tests::session::\S+) \.\.\. (\w+)', out, re.M):
        if result != 'ok' or 'close' in name or 'review' in name:
            print(json.dumps(dict(test=name, result=result)))
    sys.exit(0)


if __name__ == '__main__':
    main()
