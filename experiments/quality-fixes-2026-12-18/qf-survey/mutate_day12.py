"""Lane qf-survey, check of the rig-day-12 fix: four wrong versions, each applied alone, the tests that should
catch it run, the file written back byte for byte.  Run from the worktree root:  python -I mutate_day12.py OUT.txt
"""
import hashlib
import pathlib
import subprocess
import sys

ROOT = pathlib.Path.cwd()
TEST = r'C:\strehl-scratch\impl\qf-survey\test.ps1'
LOGS = pathlib.Path(r'C:\strehl-scratch\impl\qf-survey')
M = [
    ('Y1 the lens memory written with the held width (the wiring undone)', 'strehl-ui',
     'crates/strehl-ui/src/capture-workspace.rs', 'measure::width_to_remember(survey),',
     'survey["step"]["width"].as_f64(),', 'survey_fit_tests'),
    ('Y2 the hold never capped by the planned width (planned always None)', 'strehl-ui',
     'crates/strehl-ui/src/capture-workspace.rs', 'let planned = (plan.source != "default").then_some(plan.w0);',
     'let planned: Option<f64> = None;', 'survey_fit_tests'),
    ('Y3 the found run not grown (the review\'s 2g + 2 alone)', 'strehl-cli',
     'crates/strehl-cli/src/survey-cmd.rs', '        let (a, b) = grow(first);', '        let (a, b) = first;',
     'lib:survey_cmd'),
    ('Y4 grown once, not until stable', 'strehl-cli', 'crates/strehl-cli/src/survey-cmd.rs',
     '            if (a, b) == (a0, b0) {', '            if (a, b) == (a0, b0) || a0 < usize::MAX {',
     'lib:survey_cmd'),
]
# Y3 and Y4 live in the reader; their property test lives in strehl-ui's survey tests too.
EXTRA = {3: ('strehl-ui', 'survey_fit_tests::the_cluster_finder'), 4: ('strehl-ui', 'survey_fit_tests::the_cluster_finder')}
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
    runs = [(crate, filt)] + ([EXTRA[i]] if i in EXTRA else [])
    found = []
    try:
        for j, (c, f) in enumerate(runs):
            tag = f'ymut{i}{"abc"[j]}'
            r = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', TEST, '-Tag', tag,
                                '-Crate', c, '-Filter', f], capture_output=True, text=True)
            words = (LOGS / f'test-{tag}.log').read_bytes().decode('utf-8', 'replace').replace('\x00', '')
            failed = [ln.strip() for ln in words.splitlines() if ln.startswith('test ') and ln.rstrip().endswith('FAILED')]
            result = [ln.strip() for ln in words.splitlines() if 'test result' in ln]
            found.append(f'[{c} {f}] exit {r.returncode}; failed {failed}; {result}')
    finally:
        path.write_bytes(original)
    back = hashlib.sha256(path.read_bytes()).hexdigest() == digest
    out.append(f'{name}: ' + ' | '.join(found) + f'; restored {back}')
    print(out[-1], flush=True)
pathlib.Path(sys.argv[1]).write_text('\n'.join(out) + '\n', encoding='utf-8', newline='\n')
