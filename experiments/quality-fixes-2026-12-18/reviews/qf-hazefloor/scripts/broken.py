"""Six broken versions of the floor that the author's 35 do not have.   python -B broken.py <first> <last> [plan]      GPU tests: under the lock
In a trial checkout of 8efd12715; every file is put back. Line: version | test | exit | compiled | result | failed."""
import os
import re
import subprocess
import sys

os.chdir('C:/strehl-scratch/impl/wt/qf-review-hazejoin')
W, L, R = ('crates/strehl-gpu/src/' + n for n in ('fold.wgsl', 'lib.rs', 'relative-evidence.rs'))
P, Y, M = 'crates/strehl-core/src/pyramid-relative-evidence.rs', 'crates/strehl-core/src/pyramid.rs', 'crates/strehl-cli/src/merge_cmd.rs'
CORE = '-p strehl-core --lib -- evidence_slots relative_evidence research_knobs'
SELF, FOLD, FUZZ = '-p strehl-gpu --test self-test -- --ignored', '-p strehl-gpu --test fold relative_evidence -- --ignored', '-p strehl-gpu --test relative-evidence-fuzz the_rule -- --ignored'
CLI = '-p strehl-cli --lib -- keeps_no_cutoff trial_settings coarse_evidence relative_evidence gpu_fold self_test'
GPU = (SELF, FOLD, FUZZ)
rows = [
    ('0 unbroken', W, 'fn rel_node(n: u32)', 'fn rel_node(n: u32)', (CORE, *GPU)),
    ('1 device: the first frame\'s band gain for every frame', R, '            Some(contrast) => {\n', '            Some(contrast) => {\n                static FIRST: std::sync::OnceLock<f32> = std::sync::OnceLock::new();\n                let beta = *FIRST.get_or_init(|| beta);\n', GPU),
    ('2 CPU: the first plane\'s light for every plane', P, '            kept.clone_from(level);\n', '            if kept.len() != level.len() {\n                kept.clone_from(level);\n            }\n', (CORE, *GPU)),
    ('3 device: the noise of the next finer level', R, 'l.var_lv[k], 0, 0]', 'l.var_lv[k - 1], 0, 0]', GPU),
    ('4 CPU: the merge\'s band gain, not the frame\'s', Y, 'beta: Self::beta_for(&self.gain, frame_beta, 0),', 'beta: Self::beta_for(&self.gain, None, 0),', (CORE, *GPU)),
    ('5 CPU: no floor at the base', Y, 'unit_min: noise_unit_min(),\n        };\n        relative.add', 'unit_min: if k == base { 1e30 } else { noise_unit_min() },\n        };\n        relative.add', (CORE, *GPU)),
    ('6 the device is not tried on the rule before a render with the floor', M, '    if relative {\n        strehl_gpu::self_test_relative', '    if relative && std::env::var("STREHL_PYRAMID_COARSE_EVIDENCE").as_deref() == Ok("relative") {\n        strehl_gpu::self_test_relative', (CLI,)),
]
env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
env |= dict(CARGO_INCREMENTAL='0', CARGO_TARGET_DIR='G:/strehl-work/qf-review-hazerule/target', LOCALAPPDATA='C:/strehl-scratch/impl/qf-review-hazerule/local')
# NASM must be on the PATH and in the variable NASM, for the command line's tests
for name, p, a, b, tests in rows[int(sys.argv[1]):int(sys.argv[2]) + 1]:
    raw = open(p, 'rb').read()
    crlf = b'\r\n' in raw
    a, b = ((v.replace('\n', '\r\n') if crlf else v).encode() for v in (a, b))
    if raw.count(a) != 1:
        print(name, '| NOT APPLIED, found', raw.count(a), flush=True)
        continue
    if len(sys.argv) > 3:
        print(name, '| would apply', flush=True)
        continue
    open(p, 'wb').write(raw.replace(a, b))
    try:
        for test in tests:
            t = subprocess.run('cargo test --locked --jobs 6 %s --nocapture --test-threads 1' % test, env=env, capture_output=True, text=True, encoding='utf-8', errors='replace')
            o = t.stdout + t.stderr
            print('%s | %s | exit %d | compiled %s | %s | failed: %s' % (name, test.split(' --')[1] if '--test' in test else test.split()[1], t.returncode, 'Compiling strehl' in o and 'could not compile' not in o,
                  (re.findall(r'test result: .*?ignored', o) or [o[-400:]])[0], ', '.join(sorted(set(x.split('::')[-1] for x in re.findall(r'^    (\S+)$', o, re.M)))) or 'none'), flush=True)
    finally:
        open(p, 'wb').write(raw)
