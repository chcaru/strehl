"""Reviewer qf-review-survey: two (three) wrong versions of the lane's fix of my own, each applied alone
in the scratch worktree `exp` (the lane's head), compiled and tested, the file written back byte for byte.

    python -I rmutate.py
"""
import os
import pathlib
import subprocess
import sys

EXP = pathlib.Path(r'C:\strehl-scratch\impl\qf-review-survey\exp')
LOGS = pathlib.Path(r'C:\strehl-scratch\impl\qf-review-survey\logs')
ENV = dict(os.environ)
ENV.update(CARGO_BUILD_JOBS='4', CARGO_INCREMENTAL='0', CARGO_PROFILE_DEV_DEBUG='line-tables-only',
           CARGO_PROFILE_TEST_DEBUG='line-tables-only',
           CARGO_TARGET_DIR=r'C:\strehl-scratch\impl\qf-review-survey\exp-target')
ENV['PATH'] = r'C:\Users\chris\AppData\Local\bin\NASM;' + ENV['PATH']
for k in [k for k in ENV if k.upper().startswith('STREHL_')]:
    del ENV[k]

MUTATIONS = [
    ('R1', 'the fall-back to every long position never taken',
     'crates/strehl-cli/src/survey-cmd.rs',
     'if plan.dense_is_cluster && step.width_low && plan.longs.len() > plan.dense.len() {',
     'if false && plan.dense_is_cluster && step.width_low && plan.longs.len() > plan.dense.len() {',
     [['test', '--locked', '-p', 'strehl-cli', '--lib', '--', 'survey_cmd'],
      ['test', '--locked', '-p', 'strehl-ui', '--', 'survey_fit_tests']]),
    ('R2', "the stall timer counts another run's RAWs as the survey's",
     'crates/strehl-ui/src/capture-tools.rs',
     '            let done = if ours {\n                host.completed.min(self.total)\n            } else {\n                self.done\n            };',
     '            let done = host.completed.min(self.total);',
     [['test', '--locked', '-p', 'strehl-ui', '--', 'survey_fit_tests']]),
    ('R3', 'the plan\'s own deadline an hour late (the old 720 s limit words take over)',
     'crates/strehl-ui/src/capture-workspace.rs',
     '            (now >= deadline).then(|| {',
     '            (now >= deadline + Duration::from_secs(3600)).then(|| {',
     [['test', '--locked', '-p', 'strehl-ui', '--', 'survey_fit_tests']]),
]

out = []
for tag, what, rel, old, new, runs in MUTATIONS:
    path = EXP / rel
    original = path.read_bytes()
    text = original.decode('utf-8')
    nl = '\r\n' if '\r\n' in text else '\n'
    o, n = old.replace('\n', nl), new.replace('\n', nl)
    if text.count(o) != 1:
        out.append(f'{tag}: NOT APPLIED ({text.count(o)} matches) {what}')
        continue
    path.write_bytes(text.replace(o, n).encode('utf-8'))
    try:
        for i, args in enumerate(runs):
            log = LOGS / f'mut-{tag}-{i}.log'
            with open(log, 'w', encoding='utf-8') as fh:
                code = subprocess.run(['cargo'] + args, cwd=EXP, env=ENV, stdout=fh, stderr=subprocess.STDOUT).returncode
            body = log.read_text(encoding='utf-8', errors='replace')
            compiled = 'Compiling' in body
            failed = [l for l in body.splitlines() if l.startswith('test ') and l.endswith('FAILED')]
            result = [l for l in body.splitlines() if l.startswith('test result')]
            out.append(f'{tag} [{what}] cargo {" ".join(args)} -> exit {code}, compiled {compiled}, '
                       f'failed {failed}, {result[-1] if result else "no result line"}')
    finally:
        path.write_bytes(original)
    assert path.read_bytes() == original
print('\n'.join(out))
(LOGS / 'mutations.txt').write_text('\n'.join(out) + '\n', encoding='utf-8')
