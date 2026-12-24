"""The gap that broken version 1 shows, closed: the made stacks give every frame its own band gains.   python -B gap.py      GPU: under the lock, in the trial checkout; files put back
Two lines are added to the tests (below). Then the code as it is must pass, and version 1 must fail."""
import os
import re
import subprocess

os.chdir('C:/strehl-scratch/impl/wt/qf-review-hazejoin')
FUZZ, SELF, REL = 'crates/strehl-gpu/tests/relative-evidence-fuzz.rs', 'crates/strehl-gpu/src/selftest.rs', 'crates/strehl-gpu/src/relative-evidence.rs'
TESTS = [(FUZZ, '            dealt[half] += 1;\n', '            dealt[half] += 1;\n            let beta = beta.map(|b| b * (1.0 + 0.11 * f as f32));\n'),
         (SELF, '        let data = frame_of(planes, w, h, f, &mut rng);\n', '        let data = frame_of(planes, w, h, f, &mut rng);\n        let beta: Vec<f32> = beta.iter().map(|b| b * (1.0 + 0.11 * f as f32)).collect();\n')]
FAULT = (REL, '            Some(contrast) => {\n', '            Some(contrast) => {\n                static FIRST: std::sync::OnceLock<f32> = std::sync::OnceLock::new();\n                let beta = *FIRST.get_or_init(|| beta);\n')
env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))} | dict(CARGO_INCREMENTAL='0', CARGO_TARGET_DIR='G:/strehl-work/qf-review-hazerule/target')
was = {p: open(p, 'rb').read() for p in (FUZZ, SELF, REL)}
try:
    for name, edits in (('tests changed, code as it is', TESTS), ('tests changed, version 1', [*TESTS, FAULT])):
        for p, raw in was.items():
            open(p, 'wb').write(raw)
        for p, a, b in edits:
            raw = open(p, 'rb').read()
            a, b = ((v.replace('\n', '\r\n') if b'\r\n' in raw else v).encode() for v in (a, b))
            assert raw.count(a) == 1, (p, raw.count(a))
            open(p, 'wb').write(raw.replace(a, b))
        for test in ('--test self-test', '--test relative-evidence-fuzz the_rule'):
            t = subprocess.run('cargo test --locked --jobs 6 -p strehl-gpu %s -- --ignored --nocapture --test-threads 1' % test, env=env, capture_output=True, text=True, encoding='utf-8', errors='replace')
            o = t.stdout + t.stderr
            print('%s | %s | exit %d | compiled %s | %s | failed: %s' % (name, test, t.returncode, 'Compiling strehl' in o and 'could not compile' not in o, (re.findall(r'test result: .*?ignored', o) or [o[-500:]])[0],
                  ', '.join(sorted(set(re.findall(r'^    (\S+)$', o, re.M)))) or 'none'), flush=True)
finally:
    for p, raw in was.items():
        open(p, 'wb').write(raw)
