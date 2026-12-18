"""Lane qf-survey: each wrong fix applied alone, the test that should catch it run, the file written back byte for
byte and checked. Run from the worktree root:  python -I mutate.py OUT.txt

A mutation is (name, crate, file, text before, text after, test filter). The test run is
`cargo test --locked -p CRATE -- FILTER` through the lane's test.ps1 (its log beside it in the scratch folder).
"""
import hashlib
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path.cwd()
TEST = r'C:\strehl-scratch\impl\qf-survey\test.ps1'
M = [
    ('M1 the reader takes the closest gap only (as before)', 'strehl-cli', 'crates/strehl-cli/src/survey-cmd.rs',
     'if first.1 - first.0 >= MIN_DENSE {', 'if true {', 'lib:survey_cmd::tests::a_grid_position_inside'),
    ('M2 the survey keeps the fixed 720 s deadline', 'strehl-ui', 'crates/strehl-ui/src/capture-workspace.rs',
     'Some(p) => now + Duration::from_secs_f64(p.deadline_s),',
     'Some(_) => Self::survey_deadline(&s, now) + tools::SURVEY_TIMEOUT,', 'survey_fit_tests::the_surveys_deadline'),
    ('M3 the stall timer never runs out', 'strehl-ui', 'crates/strehl-ui/src/capture-tools.rs',
     'if quiet <= limit {', 'if quiet <= limit || quiet.is_finite() {', 'survey_fit_tests::a_stalled_survey'),
    ('M4 a survey given up on is not stopped on the host', 'strehl-ui', 'crates/strehl-ui/src/capture-workspace.rs',
     'self.stop_sequence = Some((q, now + STOP_SEQUENCE_WAIT, asked));', 'let _ = (q, asked);',
     'survey_fit_tests::a_stalled_survey'),
    ('M5 the frame count is fitted only with the exposure rule on', 'strehl-ui',
     'crates/strehl-ui/src/capture-measure.rs', '    if fits(&plan) {\n        return (plan, w0);',
     '    if fits(&plan) || !shorten {\n        return (plan, w0);', 'survey_fit_tests::a_survey_that_cannot_fit'),
    ('M6 the sweep\'s width is not used', 'strehl-ui', 'crates/strehl-ui/src/capture-workspace.rs',
     'self.pass.facts.sweep_curve.map(|(w, _)| w),', 'None,', 'survey_fit_tests::start_survey_seeds'),
    ('M7 a sweep seed takes the spec\'s cluster (no band)', 'strehl-ui', 'crates/strehl-ui/src/capture-measure.rs',
     '(None, Some(w)) => (w, Cluster::banded(w, SEED_BAND), "sweep"),',
     '(None, Some(w)) => (w, Cluster::spec(w), "sweep"),', 'survey_fit_tests::the_sweep_seeds'),
    ('M8 the pass is not ended at the give-up (it waits for a fresh state)', 'strehl-ui',
     'crates/strehl-ui/src/capture-workspace.rs', 'self.pass.stop(&words);', '',
     'survey_fit_tests::a_host_that_stops_answering'),
]
out = []
for i, (name, crate, rel, before, after, filt) in enumerate(M, 1):
    path = ROOT / rel
    original = path.read_bytes()
    digest = hashlib.sha256(original).hexdigest()
    text = original.decode('utf-8')
    if os.environ.get('QF_ONLY') and not any(name.startswith(k + ' ') for k in os.environ['QF_ONLY'].split(',')):
        continue
    if '\r\n' in text:
        before, after = before.replace('\n', '\r\n'), after.replace('\n', '\r\n')
    if text.count(before) != 1:
        out.append(f'{name}: NOT APPLIED (the text occurs {text.count(before)} times)')
        continue
    path.write_bytes(text.replace(before, after).encode('utf-8'))
    try:
        r = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', TEST, '-Tag',
                            f'mut{i}', '-Crate', crate, '-Filter', filt], capture_output=True, text=True)
        code = r.returncode
        log = pathlib.Path(r'C:\strehl-scratch\impl\qf-survey') / f'test-mut{i}.log'
        raw = log.read_bytes()
        # The log mixes a UTF-8 head with PowerShell's UTF-16 redirect: drop the NULs.
        words = raw.decode('utf-8', 'replace').replace('\x00', '')
        failed = 'test result: FAILED' in words
    finally:
        path.write_bytes(original)
    back = hashlib.sha256(path.read_bytes()).hexdigest() == digest
    out.append(f'{name}: test [{filt}] exit {code} ({"caught: a test failed" if failed else "NOT caught (no test failed)"}); '
               f'file restored byte for byte: {back}')
    print(out[-1], flush=True)
with open(sys.argv[1], 'a', encoding='utf-8', newline='\n') as fh:
    fh.write('\n'.join(out) + '\n')
