"""The contrast floor: broken versions of it in either fold and in its plumbing, each held against the tests that must catch it.

    python -B mutants.py <core|cli|gpu> [<first> <last>]      cli and gpu: under lane.py's lock (a `run` line)

Works in the lane's worktree and target folder; every file is put back after each version, and compared with git at the end.
A line: number version | test | exit | compiled | result | failed | the first thing said.
"""
import os
import re
import subprocess
import sys

WT = 'C:/strehl-scratch/impl/wt/qf-hazefloor'
os.chdir(WT)
G, C, K = 'crates/strehl-gpu/src/', 'crates/strehl-cli/src/', 'crates/strehl-core/src/'
W, L, R = G + 'fold.wgsl', G + 'lib.rs', G + 'relative-evidence.rs'
S, P, Y = K + 'evidence-slots.rs', K + 'pyramid-relative-evidence.rs', K + 'pyramid.rs'
E, M = C + 'merge_cmd/coarse-evidence.rs', C + 'merge_cmd/member-plan.rs'
FOLD = '-p strehl-gpu --test fold relative_evidence -- --ignored'
FUZZ = '-p strehl-gpu --test relative-evidence-fuzz the_rule -- --ignored'
SELF = '-p strehl-gpu --test self-test -- --ignored'
CORE = '-p strehl-core --lib -- evidence_slots relative_evidence research_knobs'
CLI = '-p strehl-cli --lib -- keeps_no_cutoff trial_settings coarse_evidence relative_evidence'
ALL = (SELF, FOLD, FUZZ)
gpu = [
    ('unbroken', W, 'fn rel_node(n: u32)', 'fn rel_node(n: u32)', ALL),
    # The two of the review of the rule that only its fuzz test caught.
    ('blend map ignored under the rule', W, 'let b = work[p.b.y + i];\n            if (b < 1.0) { o = mean', 'let b = work[p.b.y + i];\n            if (b < -1.0) { o = mean', ALL),
    ('least evidence not applied to a plane', W, '    e = max(e, REL_LEAST);\n', '', ALL),
    # The floor.
    ('no floor on the device', W, 'if (p.f.w > 0.0) {\n        let unit', 'if (p.f.w < 0.0) {\n        let unit', ALL),
    ('light is the band, not the light', R, '[r.light[k - r.finest], l.var_lv[k], 0, 0]', '[l.luma_lv[k], l.var_lv[k], 0, 0]', ALL),
    ('light kept after the differences', L, '        rec.laplacian_shown(l.scratch, sizes, &l.luma_lv, |rec| rec.relative_light(l));\n', '        rec.laplacian(l.scratch, sizes, &l.luma_lv);\n        rec.relative_light(l);\n', ALL),
    ('light of the next level', R, 'a: [l.luma_lv[k], s.width as u32, 0, s.width as u32]', 'a: [l.luma_lv[k - 1], s.width as u32, 0, s.width as u32]', ALL),
    ('light not kept for the last level', R, '(r.finest..).zip(&r.light) {', '(r.finest..).zip(&r.light[..r.light.len().saturating_sub(1)]) {', ALL),
    ('band gain of the level in hand', L, 'rec.relative_add(l, l.weight, k, scalars[0].beta);', 'rec.relative_add(l, l.weight, k, scalars[k].beta);', ALL),
    ('band gain of the base', L, 'rec.relative_add(l, l.coarse, nb, scalars[0].beta);', 'rec.relative_add(l, l.coarse, nb, scalars[nb - 1].beta);', ALL),
    ('no least noise unit', W, 'let unit = max(p.f.x * max(work[p.c.y + i], 0.0), p.f.y);', 'let unit = p.f.x * max(work[p.c.y + i], 0.0);', ALL),
    ('no least light', W, 'let l = max(light, 1.0);', 'let l = light;', ALL),
    ('evidence without light', W, 'if (light <= 0.0 || e <= 1.0) { return 0.0; }', 'if (e <= 1.0) { return 0.0; }', ALL),
    ('noise not taken off', W, 'sqrt32((e - 1.0) * unit)', 'sqrt32(e * unit)', ALL),
    ('the shader\'s own square root', W, 'let detail = sqrt32(', 'let detail = sqrt(', ALL),
    ('a square root through f64', W, 'let detail = sqrt32((e - 1.0) * unit);', 'let detail = f32(sqrt(f64((e - 1.0) * unit)));', ALL),
    ('no upper end', W, 'if (detail >= all) { return e; }', '', ALL),
    ('the ramp is a step', W, 'return e * div(detail - none, all - none);', 'return e;', ALL),
    ('the division is the shader\'s own', W, 'div(detail - none, all - none)', '((detail - none) / (all - none))', ALL),
    ('the estimate leaves the light out', R, '                self.work_len += self.sizes[k].pixels() as u64;\n                at\n            })\n            .collect();\n        self.relative', '                at\n            })\n            .collect();\n        self.relative', (FOLD, FUZZ)),
]
core = [
    ('unbroken', S, 'pub const LEAST_LIGHT: f32 = 1.0;', 'pub const LEAST_LIGHT: f32 = 1.0;', (CORE,)),
    ('no floor', P, 'Some(floor) => floor.evidence(evidence[j], own.unit(j), own.light[j]),', 'Some(_) => evidence[j],', (CORE,)),
    ('light is the band', Y, 'light: ws.chain.light(k),', 'light: ws.luma.level(k),', (CORE,)),
    ('light of the finer level\'s place', P, 'self.light.get(k - FINEST)', 'self.light.get((k - FINEST).saturating_sub(1))', (CORE,)),
    ('variance is not held to the least unit', P, '(self.beta * self.variance[j].max(0.0)).max(self.unit_min)', 'self.beta * self.variance[j].max(0.0)', (CORE,)),
    ('band gain of the level in hand', Y, 'beta: Self::beta_for(&self.gain, frame_beta, 0),', 'beta: Self::beta_for(&self.gain, frame_beta, k),', (CORE,)),
    ('noise not taken off', S, '(e - 1.0) * unit)', 'e * unit)', (CORE,)),
    ('no least light', S, 'light.max(LEAST_LIGHT)', 'light.max(1e-3)', (CORE,)),
    ('evidence without light', S, 'if light <= 0.0 || e <= 1.0', 'if e <= 1.0', (CORE,)),
    ('the ramp is a step', S, 'e * ((detail - least) / (full - least))', 'e', (CORE,)),
    ('the numbers are not read', P, 'contrast: Some(ContrastFloor::new(least, full)),', 'contrast: Some(ContrastFloor::new(least.min(0.04), full.max(0.08))),', (CORE,)),
    ('the numbers are taken without the floor', P, 'asked.filter(|on| on.contrast.is_some())', 'asked', (CORE,)),
    ('`relative` has the floor', P, 'raw.trim() == "relative" => Some(RelativeEvidence::reviewed())', 'raw.trim() == "relative" => Some(RelativeEvidence::with_floor())', (CORE,)),
]
cli = [
    ('unbroken', E, 'pub(super) fn banner', 'pub(super) fn banner', (CLI,)),
    ('the log does not name the floor', P, '            Some(floor) => write!(f, ", {floor}"),\n', '            Some(_) => Ok(()),\n', (CLI,)),
    ('the refusal names the wrong value', P, 'Some(_) => "relative-contrast",', 'Some(_) => "relative",', (CLI,)),
    ('kept keys leave the numbers out', M, 'k.starts_with("STREHL_") && !KEY_FREE', 'k.starts_with("STREHL_") && k != "STREHL_PYRAMID_COARSE_EVIDENCE_CONTRAST" && !KEY_FREE', (CLI,)),
    ('the floor does not reach the merge', E, '        relative_evidence: cfg.relative_evidence.filter(|_| !preview),\n', '        relative_evidence: cfg.relative_evidence.filter(|_| !preview).map(|_| RelativeEvidence::reviewed()),\n', (CLI,)),
]
env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
env |= dict(CARGO_INCREMENTAL='0', CARGO_TARGET_DIR='G:/strehl-work/qf-hazefloor/target', LOCALAPPDATA='C:/strehl-scratch/impl/qf-hazefloor/local',
            NASM='C:/Users/chris/AppData/Local/bin/NASM/nasm.exe')
env['PATH'] = 'C:/Users/chris/AppData/Local/bin/NASM;' + env['PATH']
if subprocess.run(['git', 'diff', '--quiet', '--', 'crates']).returncode:
    raise SystemExit('the crates differ from the last commit: a run that was stopped may have left a broken version')
before = subprocess.run(['git', 'diff'], capture_output=True).stdout
rows = dict(core=core, cli=cli, gpu=gpu)[sys.argv[1]]
first, last = (int(a) for a in sys.argv[2:4]) if len(sys.argv) > 3 else (0, len(rows) - 1)
for at, (name, p, a, b, tests) in list(enumerate(rows))[first:last + 1]:
    if os.path.exists('C:/strehl-scratch/impl/locks/quiet.flag'):
        raise SystemExit('quiet flag')
    raw = open(p, 'rb').read()
    crlf = b'\r\n' in raw
    a, b = ((v.replace('\n', '\r\n') if crlf else v).encode() for v in (a, b))
    if raw.count(a) != 1:
        print(at, name, '| NOT APPLIED, found', raw.count(a), flush=True)
        continue
    open(p, 'wb').write(raw.replace(a, b))
    try:
        for test in tests:
            t = subprocess.run('cargo test --locked --jobs 6 %s --nocapture --test-threads 1' % test, env=env, capture_output=True, text=True, encoding='utf-8', errors='replace')
            o = t.stdout + t.stderr
            why = re.findall(r'panicked at [^\n]*\n([^\n]*)', o)
            print('%d %s | %s | exit %d | compiled %s | %s | failed: %s | %s' % (
                at, name, re.sub(r' --.*| .*', '', test.split('--test ')[-1]) if '--test ' in test else test.split()[1], t.returncode,
                bool(re.search('Compiling strehl', o)) and 'could not compile' not in o,
                (re.findall(r'test result: .*?ignored', o) or ['none'])[0], ', '.join(sorted(set(x.split('::')[-1] for x in re.findall(r'^    (\S+)$', o, re.M)))) or 'none',
                (why or re.findall(r'(error[^\n]*)', o) or [''])[0][:200]), flush=True)
    finally:
        open(p, 'wb').write(raw)
print('worktree changed by the runs:', subprocess.run(['git', 'diff'], capture_output=True).stdout != before)
