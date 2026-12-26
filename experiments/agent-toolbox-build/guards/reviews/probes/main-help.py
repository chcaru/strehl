"""The whole help suite of main with the program, then the two tests of doubt on both trees, each by itself."""
import subprocess, sys, os
R = 'G:/strehl-work/tb-review-guards'
def run(tree, *words):
    env = os.environ | {'BENCH_STORE': f'{R}/store-{tree}'}; os.makedirs(env['BENCH_STORE'], exist_ok=True)
    r = subprocess.run([sys.executable, '-B', 'scripts/test-help.py', *words], cwd=f'{R}/{tree}', env=env, capture_output=True, text=True, encoding='utf-8', errors='replace')
    print('#####', tree, words, 'exit', r.returncode, flush=True)
    for l in (r.stdout + r.stderr).splitlines():
        if l.startswith(('ERROR:', 'FAIL:', 'Ran', 'OK', 'FAILED', 'RuntimeError', 'NameError', 'AssertionError')): print('  ', l[:200], flush=True)
run('tree-main'); run('tree', 'Binds.test_the_second_line_is_what_happens'); run('tree-main', 'Binds.test_the_second_line_is_what_happens')
