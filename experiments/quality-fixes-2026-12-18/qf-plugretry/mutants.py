"""qf-plugretry: run the new tests against mutants, then restore the sources byte for byte.

    python -I mutants.py WORKTREE OUTDIR

Each mutant removes one property and runs `cargo test -p strehl-capture --lib -- retry review_worker_tests`
(the power tests, the worker tests and the reviewer's worker tests). The tests that fail are listed per
mutant: the reviewer's light-restart test fails on every tree (left open), so an exit code alone says
nothing. The sources are hashed before and after.

  single-try       Retry::CALL and the fixture's FAST make one try (the old code's single try per call).
  no-owed-pay      the idle loop never tries an owed switch-off.
  no-deadline      a try may start after the call's deadline.
  clean-stop-early a clean stop returns when the owed light fails, before the camera (finding F1).
  re-owe-any       an owed attempt that met an answer is owed again (findings F2/F3).
  no-settle        an owed cut does not read the plug first, so "off" is not settled (F3).
  move-drops-light a camera-only command drops the light's owed switch-off (F4).
  owed-full-call   the light's owed attempt makes a whole call, not one try.
"""
import hashlib
import os
import re
import subprocess
import sys

WT = sys.argv[1]
OUT = sys.argv[2]
SRC = os.path.join(WT, 'crates', 'strehl-capture', 'src')
POWER = os.path.join(SRC, 'power.rs')
FIXTURE = os.path.join(SRC, 'power-fixture.rs')
WORKER = os.path.join(SRC, 'worker.rs')

MUTANTS = {
    'single-try': [
        (POWER, "    pub(crate) const CALL: Retry = Retry {\n        tries: 6,",
         "    pub(crate) const CALL: Retry = Retry {\n        tries: 1,"),
        (FIXTURE, "pub(crate) const FAST: Retry = Retry {\n    tries: 6,",
         "pub(crate) const FAST: Retry = Retry {\n    tries: 1,"),
    ],
    'no-owed-pay': [
        (WORKER, "                    pay_owed_off(rig, &mut camera, &s);\n",
         "                    let _ = rig;\n"),
    ],
    'no-deadline': [
        (POWER, "Err(e) if tried < tries && start.elapsed() + policy.wait < policy.deadline => {",
         "Err(e) if tried < tries => {"),
    ],
    'clean-stop-early': [
        (WORKER, "    let mut failed = light.is_err();\n",
         "    if let Err(e) = &light {\n        return format!(\"{e:#}: the record is left for the watchdog\");\n    }\n"
         "    let mut failed = light.is_err();\n"),
    ],
    're-owe-any': [
        (WORKER, "                Err(e) if crate::power::unanswered(e) => {",
         "                Err(e) if crate::power::unanswered(e) || !e.to_string().is_empty() => {"),
    ],
    'no-settle': [
        (WORKER, "    if rig.read_with(Outlet::Camera, Retry::ONCE)?[\"on\"] != true {",
         "    if false && rig.read_with(Outlet::Camera, Retry::ONCE)?[\"on\"] != true {"),
    ],
    'move-drops-light': [
        (WORKER, "        | Action::Scan { .. } => (false, connected),",
         "        | Action::Scan { .. } => (true, connected),"),
    ],
    'owed-full-call': [
        (WORKER, "                .set_with(Outlet::Light, false, Retry::ONCE)\n                .map(|_| true),",
         "                .set(Outlet::Light, false)\n                .map(|_| true),"),
    ],
}


def digest(path):
    return hashlib.sha256(open(path, 'rb').read()).hexdigest()


def main():
    os.makedirs(OUT, exist_ok=True)
    files = [POWER, FIXTURE, WORKER]
    before = {f: digest(f) for f in files}
    saved = {f: open(f, 'rb').read() for f in files}
    report = []
    try:
        for name, edits in MUTANTS.items():
            for path, old, new in edits:
                text = saved[path].decode('utf-8')
                assert text.count(old) == 1, (name, path, text.count(old))
                open(path, 'wb').write(text.replace(old, new).encode('utf-8'))
            log = os.path.join(OUT, 'mutant-%s.txt' % name)
            with open(log, 'w') as f:
                code = subprocess.call(['cargo', 'test', '--locked', '--jobs', '6', '-p', 'strehl-capture', '--lib',
                                        '--', '--test-threads', '6', 'retry', 'review_worker_tests'],
                                       cwd=WT, stdout=f, stderr=subprocess.STDOUT)
            text = open(log, encoding='utf-8', errors='replace').read()
            compiled = 'Compiling strehl-capture' in text
            failed = sorted(set(re.findall(r'^test (\S+) \.\.\. FAILED', text, re.M)))
            summary = re.findall(r'^test result: .*$', text, re.M)
            report.append('%s exit=%d compiled=%s %s' % (name, code, compiled, summary[-1] if summary else ''))
            report.extend('    FAILED ' + t for t in failed)
            for path in files:
                open(path, 'wb').write(saved[path])
    finally:
        for path in files:
            open(path, 'wb').write(saved[path])
    after = {f: digest(f) for f in files}
    report.append('restored byte for byte: %s' % (before == after))
    open(os.path.join(OUT, 'mutants.txt'), 'w').write('\n'.join(report) + '\n')
    print('\n'.join(report))


if __name__ == '__main__':
    main()
