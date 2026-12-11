"""Controls for C5's tests: each mutation must make its test fail.

Applies one mutation at a time to the worktree, runs the named tests, records
the exit code and the failing tests, and restores the file with git.
"""
import os
import subprocess
import sys

WT = 'C:/strehl-scratch/impl/wt/c5'
LAMP = 'crates/strehl-cli/src/lamp-check-cmd.rs'
SURVEY = 'crates/strehl-cli/src/survey-cmd.rs'

MUTATIONS = [
    ('M1 rms of raw levels, not relative to the median', LAMP,
     'let rel: Vec<f64> = levels.iter().map(|v| v / median).collect();',
     'let rel: Vec<f64> = levels.iter().map(|v| v / median * 100.0).collect();',
     'lamp_check'),
    ('M2 the step reported at the frame before it', LAMP,
     '.map(|(i, d)| (i + 1, d.abs()))',
     '.map(|(i, d)| (i, d.abs()))',
     'lamp_check'),
    ('M3 the steady limit at 2 %', LAMP,
     'pub const STEADY_RMS: f64 = 0.005;',
     'pub const STEADY_RMS: f64 = 0.02;',
     'lamp_check'),
    ('M4 the short rung never moves', SURVEY,
     'if self.class(nearest) < 2 {',
     'if self.class(nearest) < 3 {',
     'survey_cmd'),
    ('M5 the short rung may be longer than the glints allow', SURVEY,
     '.filter(|&(_, s)| {\n                s <= t * (1.0 + 1e-9)',
     '.filter(|&(_, s)| {\n                s <= t * 2.0',
     'survey_cmd'),
    ('M6 banded middles tried first', SURVEY,
     'Some(_) => &[Some(false), Some(true)],',
     'Some(_) => &[Some(true), Some(false)],',
     'survey_cmd'),
]


def main():
    env = dict(os.environ)
    env['CARGO_BUILD_JOBS'] = '8'
    out = []
    for name, path, old, new, tests in MUTATIONS:
        full = os.path.join(WT, path)
        text = open(full, encoding='utf-8', newline='').read()
        crlf = '\r\n' in text
        o, n = (old.replace('\n', '\r\n'), new.replace('\n', '\r\n')) if crlf else (old, new)
        if text.count(o) != 1:
            out.append(f'{name}: pattern found {text.count(o)} times, not applied')
            continue
        open(full, 'w', encoding='utf-8', newline='').write(text.replace(o, n))
        try:
            r = subprocess.run(['cargo', 'test', '--locked', '-p', 'strehl-cli', '--lib', '--', tests],
                               cwd=WT, env=env, capture_output=True, text=True)
            failed = [l.split()[1] for l in r.stdout.splitlines() if l.startswith('test ') and l.endswith('FAILED')]
            summary = [l for l in r.stdout.splitlines() if l.startswith('test result')]
            compiled = 'Compiling strehl-cli' in r.stderr
            out.append(f'{name}: exit {r.returncode}, compiled {compiled}, {summary}, failed {failed}')
        finally:
            subprocess.run(['git', 'checkout', '--', path], cwd=WT, check=True)
    print('\n'.join(out))


if __name__ == '__main__':
    sys.exit(main())
