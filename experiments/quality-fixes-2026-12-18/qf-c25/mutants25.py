"""Candidate 25: broken versions of the joined code, each held against the tests that must catch it. After the review's mutants.py.

    python -B mutants25.py <cpu|gpu> [<part of a name>]        gpu: under lane25.py's lock (a `run` line)

Works in the lane's worktree and target folder; every file is put back after each version, and compared with git at the end.
A line: version | test | exit | compiled | result | the first thing said.
"""
import os
import re
import subprocess
import sys

WT = 'C:/strehl-scratch/impl/wt/qf-c25'
os.chdir(WT)
G, C = 'crates/strehl-gpu/src/', 'crates/strehl-cli/src/'
W, L, R = G + 'fold.wgsl', G + 'lib.rs', G + 'relative-evidence.rs'
O, E, P, M = C + 'merge_cmd/optical-restore.rs', C + 'merge_cmd/coarse-evidence.rs', C + 'pixel-shift-report.rs', C + 'merge_cmd.rs'
FOLD = '-p strehl-gpu --test fold relative_evidence -- --ignored'
FUZZ = '-p strehl-gpu --test relative-evidence-fuzz the_rule -- --ignored'
SELF = '-p strehl-gpu --test self-test -- --ignored'
CLI = '-p strehl-cli --lib -- keeps_no_cutoff trial_settings coarse_evidence relative_evidence'
gpu = [
    ('unbroken', W, 'fn rel_node(n: u32)', 'fn rel_node(n: u32)', (FOLD, FUZZ, SELF)),
    ('blend map ignored under the rule', W, 'let b = work[p.b.y + i];\n            if (b < 1.0) { o = mean', 'let b = work[p.b.y + i];\n            if (b < -1.0) { o = mean', (FOLD, FUZZ, SELF)),
    ('least evidence not applied to a plane', W, 'let e = max(work[p.a.y + i], REL_LEAST);', 'let e = work[p.a.y + i];', (FOLD, FUZZ, SELF)),
    ('scale leaves the tail out', W, 'for (var slot = 0u; slot < REL_SLOTS; slot = slot + 1u) {\n            scale', 'for (var slot = 0u; slot < REL_LIVE; slot = slot + 1u) {\n            scale', (SELF,)),
    ('only the first half shares', R, 'for half in 0..2 {\n            let mut rec', 'for half in 0..1 {\n            let mut rec', (SELF,)),
    ('the join skips the last level', R, '        for (at, n) in levels {\n            if n * floats', '        for (at, n) in levels.into_iter().rev().skip(1) {\n            if n * floats', (SELF,)),
    ('the estimate counts one half', L, 'Ok((layout.work_len + each * accumulators) * 4)', 'Ok((layout.work_len + each * accumulators.min(1)) * 4)', (FOLD,)),
]
cpu = [
    ('unbroken', O, 'fn trial_setting()', 'fn trial_setting()', (CLI,)),
    ('guard without STREHL_SITE_HITS', O, 'matches!(crate::site_hits::active(), Ok(true)),\n            crate', 'false,\n            crate', (CLI,)),
    ('guard without STREHL_HOT_SITES', O, '(crate::hot_sites::requested(), crate::hot_sites::ENV),\n        (coarse', '(false, crate::hot_sites::ENV),\n        (coarse', (CLI,)),
    ('guard without the rule', O, '(coarse_evidence::asked().is_some(), coarse_evidence::ENV),', '(false, coarse_evidence::ENV),', (CLI,)),
    ('record without name_repairs', P, '        name_repairs(&mut doc);\n        crate', '        crate', (CLI,)),
    ('record without name_in_record', P, '        crate::merge_cmd::coarse_evidence::name_in_record(&mut doc);\n', '', (CLI,)),
    ('a repair is not asked what its original was', E, '            original_without_rule(&plan.photo, log.as_ref().map(Path::new))?;\n', '            let _ = (&plan.photo, &log);\n', (CLI,)),
    ('a repair does not read the log', E, '(log, SAYS_ON),\n    ] {', '(log.filter(|_| false), SAYS_ON),\n    ] {', (CLI,)),
    ('key: the refinement leaves the rule out', C + 'merge_cmd/member-plan.rs', 'k.starts_with("STREHL_") && !KEY_FREE', 'k.starts_with("STREHL_") && k != strehl_core::pyramid::COARSE_EVIDENCE_ENV && !KEY_FREE', (CLI,)),
    ('key: the highlight plan leaves the rule out', C + 'highlight-plan-journal.rs', '    "STREHL_UI_PROGRESS",\n];', '    "STREHL_UI_PROGRESS",\n    "STREHL_PYRAMID_COARSE_EVIDENCE",\n];', (CLI,)),
    ('the plan forgets the tail slot', 'crates/strehl-core/src/pyramid-relative-evidence.rs', 'places * (1 + SLOTS * (1 + planes))', 'places * (1 + (SLOTS - 1) * (1 + planes))', (CLI,)),
    ('the room check counts one half', E, '1 + u64::from(halves && cfg.relative_evidence.is_some())', '1 + 0 * u64::from(halves && cfg.relative_evidence.is_some())', (CLI,)),
]
cpu.append(('the desktop build refuses the rule', 'crates/strehl-core/src/pyramid-relative-evidence.rs', '        if cfg.mean_coarse', '        if cfg!(feature = "temporal-energy") {\n            return Some("a research feature is compiled into the fold");\n        }\n        if cfg.mean_coarse', ('-p strehl-ui --test packaged-features --',)))
env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
env |= dict(CARGO_INCREMENTAL='0', CARGO_TARGET_DIR='G:/strehl-work/qf-c25/target', LOCALAPPDATA='C:/strehl-scratch/impl/qf-c25/local',
            NASM='C:/Users/chris/AppData/Local/bin/NASM/nasm.exe')
env['PATH'] = 'C:/Users/chris/AppData/Local/bin/NASM;' + env['PATH']
before = subprocess.run(['git', 'diff'], capture_output=True).stdout
for name, p, a, b, tests in [m for m in dict(cpu=cpu, gpu=gpu)[sys.argv[1]] if len(sys.argv) < 3 or sys.argv[2] in m[0]]:
    if os.path.exists('C:/strehl-scratch/impl/locks/quiet.flag'):
        raise SystemExit('quiet flag')
    raw = open(p, 'rb').read()
    crlf = b'\r\n' in raw
    a, b = ((v.replace('\n', '\r\n') if crlf else v).encode() for v in (a, b))
    if raw.count(a) != 1:
        print(name, '| NOT APPLIED, found', raw.count(a), flush=True)
        continue
    open(p, 'wb').write(raw.replace(a, b))
    try:
        for test in tests:
            t = subprocess.run('cargo test --locked --jobs 6 %s --nocapture --test-threads 1' % test, env=env, capture_output=True, text=True, encoding='utf-8', errors='replace')
            o = t.stdout + t.stderr
            why = re.findall(r'panicked at [^\n]*\n([^\n]*)', o)
            print('%s | %s | exit %d | compiled %s | %s | failed: %s | %s' % (
                name, re.sub(r' --.*', '', test.split('--test ')[-1]) if '--test' in test else 'strehl-cli', t.returncode, bool(re.search('Compiling strehl', o)) and 'could not compile' not in o,
                (re.findall(r'test result: .*?ignored', o) or ['none'])[0], ', '.join(sorted(set(x.split('::')[-1] for x in re.findall(r'^    (\S+)$', o, re.M)))) or 'none',
                (why or re.findall(r'(error[^\n]*)', o) or [''])[0][:170]), flush=True)
    finally:
        open(p, 'wb').write(raw)
print('worktree changed by the runs:', subprocess.run(['git', 'diff'], capture_output=True).stdout != before)
