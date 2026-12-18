"""Reviewer qf-review-survey: two (three) wrong versions of the lane's fix of my own, each applied alone
in the scratch worktree `exp` (the lane's head), compiled and tested, the file written back byte for byte.

    python -I rmutate.py
"""
import os
import pathlib
import subprocess
import sys

EXP = pathlib.Path(r'C:\strehl-scratch\impl\wt\qf-review-survey')
LOGS = pathlib.Path(r'C:\strehl-scratch\impl\qf-review-survey\logs')
ENV = dict(os.environ)
ENV.update(CARGO_BUILD_JOBS='4', CARGO_INCREMENTAL='0', CARGO_PROFILE_DEV_DEBUG='line-tables-only',
           CARGO_PROFILE_TEST_DEBUG='line-tables-only',
)
ENV['PATH'] = r'C:\Users\chris\AppData\Local\bin\NASM;' + ENV['PATH']
for k in [k for k in ENV if k.upper().startswith('STREHL_')]:
    del ENV[k]

MUTATIONS = [
    ('F1', 'the review: the fall-back never taken',
     'crates/strehl-cli/src/survey-cmd.rs',
     '    if !plan.dense_is_cluster || plan.longs.len() <= plan.dense.len() {',
     '    if true || !plan.dense_is_cluster || plan.longs.len() <= plan.dense.len() {',
     [['test', '--locked', '-p', 'strehl-cli', '--lib', '--', 'survey_cmd']]),
    ('F2', 'the review: no fall-back when the cluster gives no width (the lane\'s rule)',
     'crates/strehl-cli/src/survey-cmd.rs',
     '    if step.width.is_none() {',
     '    if false && step.width.is_none() {',
     [['test', '--locked', '-p', 'strehl-cli', '--lib', '--', 'survey_cmd']]),
    ('R2', "the stall timer counts another run's RAWs as the survey's",
     'crates/strehl-ui/src/capture-tools.rs',
     '            let done = if ours {\n                host.completed.min(self.total)\n            } else {\n                self.done\n            };',
     '            let done = host.completed.min(self.total);',
     [['test', '--locked', '-p', 'strehl-ui', '--', 'survey_fit_tests']]),
    ('D4', 'a survey given up on before the host named it is not watched (decision 4 undone)',
     'crates/strehl-ui/src/capture-workspace.rs',
     '            if run.by_request() && run.named().is_none() {',
     '            if false && run.by_request() && run.named().is_none() {',
     [['test', '--locked', '-p', 'strehl-ui', '--', 'survey_fit_tests']]),
    ('G2', 'the clusters as before (25 frames w / 5 apart; the sweep seed w0 / 7.5)',
     'crates/strehl-ui/src/capture-measure.rs',
     'pub(crate) const CLUSTER_KNOWN: usize = 41;\npub(crate) const CLUSTER_KNOWN_PER_WIDTH: f64 = 4.0;',
     'pub(crate) const CLUSTER_KNOWN: usize = 25;\npub(crate) const CLUSTER_KNOWN_PER_WIDTH: f64 = 5.0;',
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
            log = LOGS / f'mut3-{tag}-{i}.log'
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
(LOGS / 'mutations3.txt').write_text('\n'.join(out) + '\n', encoding='utf-8')
