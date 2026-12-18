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
    ('S1', "the owner's Stop of an unnamed survey keeps its RAWs (discard flag false)",
     'crates/strehl-ui/src/capture-workspace.rs',
     'self.stop_unnamed = Some((run.clone(), Instant::now() + STOP_SEQUENCE_WAIT, true));',
     'self.stop_unnamed = Some((run.clone(), Instant::now() + STOP_SEQUENCE_WAIT, false));',
     [['test', '--locked', '-p', 'strehl-ui', '--', 'survey_fit_tests']]),
    ('S2', "the owner's watch lapses with the wait (the review's fix undone)",
     'crates/strehl-ui/src/capture-workspace.rs',
     '                None if !lost && (discard || now <= until) => {',
     '                None if !lost && now <= until => {',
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
            log = LOGS / f'mut4-{tag}-{i}.log'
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
(LOGS / 'mutations4.txt').write_text('\n'.join(out) + '\n', encoding='utf-8')
