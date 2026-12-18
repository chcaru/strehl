"""Review qf-cutoff: break each rule of the steady cutoff once and see which unit tests fail.

    python -I mutants.py <worktree> <log dir>

Each mutant replaces one exact piece of text (it must occur once), runs
`cargo test --locked -p strehl-cli --lib -- optical_restore short_rules ui_progress steady gear_rules`, records the
exit code, whether strehl-cli was compiled, and the failed tests, then restores the file from a copy taken first
(also on error). The lean environment of the round's README is the caller's.
"""
import pathlib
import re
import shutil
import subprocess
import sys

wt = pathlib.Path(sys.argv[1])
logs = pathlib.Path(sys.argv[2])
OR = 'crates/strehl-cli/src/merge_cmd/optical-restore.rs'
ST = 'crates/strehl-cli/src/merge_cmd/restore-steady.rs'
MUTANTS = [
    ('m1-rule-disabled', OR, '        && !(measured && found.screen.pass)\n',
     '        && !(measured && found.screen.pass)\n        && std::hint::black_box(false)\n'),
    ('m2-rule-on-passing-fits', OR, '        && !(measured && found.screen.pass)\n', '        && std::hint::black_box(true)\n'),
    ('m3-green-before-stored', ST,
     '    } else if stored {\n        Used::Stored\n    } else if green.stands() {\n        Used::Green\n',
     '    } else if green.stands() {\n        Used::Green\n    } else if stored {\n        Used::Stored\n'),
    ('m4-borrow-any-band', OR, '    let stored = stand_in_screened(source, model, store);\n',
     '    let stored = stand_in(source, model, store);\n'),
    ('m5-green-branch-uses-joint', OR, '            cutoffs: from_green(green.fit),\n',
     '            cutoffs: from_green(joint),\n'),
    ('m6-short-stack-takes-stand-in', OR, '                if steady.is_none()\n                    && ',
     '                if '),
    ('m7-ceiling-test-at-grid-end-only', ST, '        let fails = if fit >= ceiling - 2.0 * step - 1e-9 {\n',
     '        let fails = if fit >= ceiling - 1e-9 {\n'),
]
CMD = ['cargo', 'test', '--locked', '-p', 'strehl-cli', '--lib', '--', 'optical_restore', 'short_rules',
       'ui_progress', 'steady', 'gear_rules']
summary = []
for name, rel, old, new in MUTANTS:
    path = wt / rel
    keep = path.with_suffix('.rs.orig-review')
    shutil.copyfile(path, keep)
    try:
        text = path.read_text(encoding='utf-8')
        assert text.count(old) == 1, (name, text.count(old))
        path.write_text(text.replace(old, new), encoding='utf-8', newline='\n')
        r = subprocess.run(CMD, cwd=wt, capture_output=True, text=True, encoding='utf-8', errors='replace')
        out = r.stdout + r.stderr
        (logs / ('mutant-%s.log' % name)).write_text(out, encoding='utf-8')
        compiled = 'Compiling strehl-cli' in out
        failed = sorted(set(re.findall(r'^    (\S+)$', out, re.M)))
        res = re.findall(r'test result: \S+\. (\d+) passed; (\d+) failed', out)
        line = '%s exit %d compiled %s result %s failed %s' % (name, r.returncode, compiled, res, failed)
    finally:
        shutil.copyfile(keep, path)
        keep.unlink()
    print(line, flush=True)
    summary.append(line)
(logs / 'mutants-summary.txt').write_text('\n'.join(summary) + '\n', encoding='utf-8')
