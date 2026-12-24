"""What the review of the floor found uncaught, now broken again in a scratch copy of the sources: each must fail a test.

    python -B gap.py build      the test programs of each version, kept apart (no render lock: it only compiles)
    python -B gap.py run        runs them: under lane.py's lock (a `run` line)

`copy` has a target folder of its own: cargo takes the two trees for one, and would hand a broken program to the worktree.
`copy` is `git archive` of the commit in hand: crates, third-party, Cargo files, and what the crates include from the experiments.
A line: version | test | exit | result | failed | the first thing said.
"""
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys

COPY = pathlib.Path('C:/strehl-scratch/impl/qf-hazefloor/copy')
KEPT = pathlib.Path('G:/strehl-work/qf-hazefloor/gap')
R, M = 'crates/strehl-gpu/src/relative-evidence.rs', 'crates/strehl-cli/src/merge_cmd.rs'
GPU = [('strehl-gpu', ['--test', 'self-test'], ['--ignored']), ('strehl-gpu', ['--test', 'relative-evidence-fuzz'], ['the_rule', '--ignored'])]
CLI = [('strehl-cli', ['--lib'], ['a_render_with_the_rule_first_tests_the_device_on_it'])]
FIRST = '''            Some(contrast) => {
                static FIRST: std::sync::OnceLock<f32> = std::sync::OnceLock::new();
                let beta = *FIRST.get_or_init(|| beta);
'''
VERSIONS = [
    ('0 intact', None, '', '', GPU + CLI),
    ('1 device: the first frame\'s band gain for every frame', R, '            Some(contrast) => {\n', FIRST, GPU),
    ('6 the self-test is skipped with the floor', M, '    if relative {\n        device_test(',
     '    if relative && std::env::var("STREHL_PYRAMID_COARSE_EVIDENCE").as_deref() == Ok("relative") {\n        device_test(', CLI),
    ('6b the render does not ask for the rule\'s test', M, 'gpu_self_test(self.merge.config().relative_evidence.is_some())', 'gpu_self_test(false)', CLI),
]
env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
env |= dict(CARGO_INCREMENTAL='0', CARGO_TARGET_DIR='G:/strehl-work/qf-hazefloor/target-copy', LOCALAPPDATA='C:/strehl-scratch/impl/qf-hazefloor/local',
            NASM='C:/Users/chris/AppData/Local/bin/NASM/nasm.exe')
env['PATH'] = 'C:/Users/chris/AppData/Local/bin/NASM;' + env['PATH']


def program(v, crate, which):
    return KEPT / ('v%s-%s%s.exe' % (VERSIONS[v][0].split()[0], crate, which[-1].strip('-') and '-' + which[-1].strip('-')))


def build():
    KEPT.mkdir(parents=True, exist_ok=True)
    for v, (name, path, a, b, tests) in enumerate(VERSIONS):
        raw = None
        if path:
            raw = (COPY / path).read_bytes()
            crlf = b'\r\n' in raw
            a, b = ((s.replace('\n', '\r\n') if crlf else s).encode() for s in (a, b))
            assert raw.count(a) == 1, (name, raw.count(a))
            (COPY / path).write_bytes(raw.replace(a, b))
        try:
            for crate, which, _ in tests:
                t = subprocess.run(['cargo', 'test', '--locked', '--jobs', '6', '-p', crate, *which, '--no-run', '--message-format', 'json'],
                                   cwd=COPY, env=env, capture_output=True, text=True, encoding='utf-8', errors='replace')
                made = [m['executable'] for m in map(json.loads, (s for s in t.stdout.splitlines() if s.startswith('{'))) if m.get('executable') and m['profile']['test']]
                print(name, '|', crate, *which, '| exit', t.returncode, '| compiled', crate in ''.join(re.findall('Compiling [^\n]*', t.stderr)), '|', made, flush=True)
                if t.returncode or len(made) != 1:
                    raise SystemExit(t.stderr[-3000:])
                shutil.copyfile(made[0], program(v, crate, which))
        finally:
            if raw is not None:
                (COPY / path).write_bytes(raw)


def run():
    for v, (name, *_, tests) in enumerate(VERSIONS):
        for crate, which, args in tests:
            t = subprocess.run([program(v, crate, which), *args, '--nocapture', '--test-threads', '1'], cwd=COPY / 'crates' / crate, env=env,
                               capture_output=True, text=True, encoding='utf-8', errors='replace')
            o = t.stdout + t.stderr
            print('%s | %s | exit %d | %s | failed: %s | %s' % (
                name, crate + ' ' + which[-1], t.returncode, (re.findall(r'test result: .*?ignored', o) or [o[-300:]])[0],
                ', '.join(sorted({x.split('::')[-1] for x in re.findall(r'^    (\S+)$', o, re.M)})) or 'none',
                (re.findall(r'panicked at [^\n]*\n([^\n]*)', o) or [''])[0][:220]), flush=True)


dict(build=build, run=run)[sys.argv[1]]()
