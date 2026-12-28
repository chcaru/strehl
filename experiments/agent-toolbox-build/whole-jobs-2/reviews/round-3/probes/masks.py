"""Point 3: real-fill.py with a file that names three made places. Every line that comes out is searched for every name and path."""
from base import *
import re, shutil
SCRIPT = S + '/../experiments/agent-toolbox-build/whole-jobs-2/real-fill.py'
class P(T.Whole):
    def test_it(self):
        a, b, c = self.root / 'Qa1' / 'fly', self.root / 'Zeta session 2' / 'x9', self.root / 'Kästen' / 'Käfer 7'
        for d in (a, b, c): shutil.copytree(self.shots, d)
        for m in ('m1', 'm2'): (self.root / 'maps' / m).mkdir(parents=True); (self.root / 'maps' / m / f'{m}-warp.txt').write_text('w')
        st = self.root / 'stacks.json'
        st.write_text(json.dumps({'stacks': {'one': {'path': str(a), 'map': str(self.root / 'maps/m1/m1-warp.txt')}, 'two': [str(b).replace('\\', '/') + '/', str(self.root / 'maps/m2/m2-warp.txt')], 'three': {'path': str(c)}}}), encoding='utf-8')
        names = ['Qa1', 'fly', 'Zeta session 2', 'x9', 'Kästen', 'Käfer 7', 'm1-warp.txt', 'm2-warp.txt', 'maps']
        def run(what, *w, program=None):
            p = self.start([sys.executable, '-B', SCRIPT, '--stacks', st, '--at', 400, 400, '--size', 16, '--store', self.root / 'keeper', '--program', program or self.program, *w], PYTHONIOENCODING='utf-8')
            p.wait(120); p.reader.join(5); said = ''.join(p.said)
            say(f'{what}: exit {p.returncode}; said {len(said)} letters; names that came out:', [n for n in names if re.search(rf'(?<![A-Za-z0-9]){re.escape(n)}(?![A-Za-z0-9])', said, re.I)], '| store made:', (self.root / 'keeper').exists()); return said
        for l in ('one', 'two', 'three'): said = run(f'--dry {l}', '--dry', '--label', l)
        say('its words:', said[-330:].strip().replace('\n', ' / '))
        run('a label that is not there', '--dry', '--label', 'four')
        for d in (b,): shutil.rmtree(d)
        say(run('shots that are gone', '--dry', '--label', 'two').strip()[-120:])
        bad = self.root / 'strehl-b.py'; n = [str(a), str(b), str(c)]
        bad.write_text('import json, sys\nfor f in %r:\n    p = f.split(chr(92)); print(f, repr(f), json.dumps(f), f.replace(chr(92), "/"), p[-1], p[-2], p[-1] + "_0001.ARW", chr(92).join(p[-2:]), "ends in", p[-1] + "."); print("escaped", json.dumps(p[-1]), ascii(p[-2]))\nsys.exit(4)\n' % n, 'utf-8')
        prog = bad.with_suffix('.cmd'); prog.write_text(self.program.read_text().replace('engine.py', bad.name))
        import hashlib as h
        said = run('an engine that names all three and fails', '--label', 'one', '--sha256', h.sha256(prog.read_bytes()).hexdigest(), program=prog)
        say('escaped forms left:', re.findall(r'escaped .*', said))
go(P, 'test_it')
