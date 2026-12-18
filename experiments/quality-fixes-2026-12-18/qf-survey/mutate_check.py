"""Lane qf-survey, check of the review's follow-up: two wrong versions of the follow-up of the lane's own,
each applied alone, the tests that should catch it run, the file written back byte for byte.
Run from the worktree root:  python -I mutate_check.py OUT.txt
"""
import hashlib
import pathlib
import subprocess
import sys

ROOT = pathlib.Path.cwd()
TEST = r'C:\strehl-scratch\impl\qf-survey\test.ps1'
LOGS = pathlib.Path(r'C:\strehl-scratch\impl\qf-survey')
M = [
    ('X1 the watch of an unnamed survey never ends (its wait ignored)', 'strehl-ui',
     'crates/strehl-ui/src/capture-workspace.rs', 'None if !lost && Instant::now() <= until => {',
     'None if !lost => {', 'survey_fit_tests'),
    ('X2 the fall-back threshold at five widths, not six', 'strehl-cli', 'crates/strehl-cli/src/survey-cmd.rs',
     'pub const CLUSTER_MIN_SPAN_WIDTHS: f64 = 6.0;', 'pub const CLUSTER_MIN_SPAN_WIDTHS: f64 = 5.0;',
     'lib:survey_cmd'),
]
out = []
for i, (name, crate, rel, before, after, filt) in enumerate(M, 1):
    path = ROOT / rel
    original = path.read_bytes()
    digest = hashlib.sha256(original).hexdigest()
    text = original.decode('utf-8')
    if text.count(before) != 1:
        out.append(f'{name}: NOT APPLIED ({text.count(before)} matches)')
        continue
    path.write_bytes(text.replace(before, after).encode('utf-8'))
    try:
        r = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', TEST, '-Tag',
                            f'xmut{i}', '-Crate', crate, '-Filter', filt], capture_output=True, text=True)
        words = (LOGS / f'test-xmut{i}.log').read_bytes().decode('utf-8', 'replace').replace('\x00', '')
    finally:
        path.write_bytes(original)
    back = hashlib.sha256(path.read_bytes()).hexdigest() == digest
    failed = [ln.strip() for ln in words.splitlines() if ln.startswith('test ') and ln.rstrip().endswith('FAILED')]
    result = [ln.strip() for ln in words.splitlines() if 'test result' in ln]
    out.append(f'{name}: [{filt}] exit {r.returncode}; failed {failed}; {result}; restored {back}')
    print(out[-1], flush=True)
pathlib.Path(sys.argv[1]).write_text('\n'.join(out) + '\n', encoding='utf-8', newline='\n')
