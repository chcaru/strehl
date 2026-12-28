"""The bench's cures taken out in a copy of scripts/, and roads round them: python -B pymut.py"""
import pathlib, subprocess, sys, os
S = pathlib.Path('G:/strehl-work/tb-review-engine-recipe/sc/scripts'); T = str(S/'test-bench-given.py')
def run(): 
    r = subprocess.run([sys.executable, '-B', T], capture_output=True, text=True); return [l for l in r.stderr.splitlines() if l.startswith(('FAIL', 'ERROR', 'Ran', 'OK'))]
print('none', run())
for name, f, a, b in (('refusal in given.py', 'bench/given.py', "    if not asked:\n        return ''\n    file, sha", "    return ''\n    file, sha"),
                      ('any hash will do', 'bench/given.py', 'if any(its == sha for _, its in took)', 'if took'),
                      ('lines not shown by _run', 'bench/__init__.py', 'for line in _given.lines(said):', 'for line in []:'),
                      ('lines not shown by render', 'bench/render.py', 'for line in given.lines(said):', 'for line in []:'),
                      ('_run asks nothing', 'bench/__init__.py', 'asked = _given.asked(env, cmd)', 'asked = None'),
                      ('render.fold asks nothing', 'bench/render.py', "if not _took(handed, seen, part / 'render.log', program, label):", 'if False:'),
                      ('render.run asks nothing', 'bench/render.py', '    _took(asked, seen, log, command[0], name)\n', ''),
                      ('hash not noted by hand', 'bench/render.py', "if handed else []", 'if False else []')):
    p = S/f; t = p.read_text('utf-8'); assert t.count(a) == 1, name; p.write_text(t.replace(a, b), 'utf-8')
    try: print(name, run())
    finally: p.write_text(t, 'utf-8')
# roads round it: the test's own made-up old engine, asked in other ways
src = (S/'test-bench-given.py').read_text('utf-8').split("if __name__ == '__main__'")[0]
sys.argv = [T]; g = {'__file__': T, '__name__': 'probe'}; exec(compile(src, T, 'exec'), g)
class Roads(g['Given']):
    def runTest(self):
        import shutil, json
        (self.engine/'old').write_text(''); render, bench, F = g['render'], g['bench'], f"{g['SWITCH']}={self.file}"
        rec = self.root/'r.toml'; rec.write_text(f'[merge]\nrestore_from = {json.dumps(str(self.file))}\n')
        other = self.engine/'program-9.cmd'; shutil.copyfile(self.program, other)
        for what, cmd, env in (('render.run, --set in the words', [self.program, 'window', 'w', '--set', F], {}), ('render.run, --recipe', [self.program, 'stack', self.shots, '--recipe', rec], {}),
                               ('render.run, a program not called strehl', [other, 'stack', self.shots], {g['SWITCH']: str(self.file)}), ('render.run, the usual way', [self.program, 'stack', self.shots], {g['SWITCH']: str(self.file)})):
            print(what, '->', self.heard(lambda: render.run('j', 1, cmd, env=env)['stopped'])[0][:70] or 'PASSES, NOTHING SAID')
        print('_run, a recipe in the words ->', str(self.heard(lambda: bench._run([self.program, 'stack', self.shots, '--recipe', rec], dict(os.environ), self.root/'log.txt'))[0])[:70])
import unittest; unittest.TextTestRunner(verbosity=0).run(Roads())
