exec(open('p5.py').read().split("KEEP = (")[0])
def t(self):
    f = self.root / 'my-notes.txt'; f.write_text('mine\n'); r = self.quietly(lambda: self.A(self.window, trace=f))
    say('a trace named as a file that was there:', r[0], '| it holds now:', f.read_text().splitlines())
P.test_t = t
for n in [n for n in dir(P) if n.startswith('test_') and n != 'test_t']: setattr(P, n, None)
r = unittest.TextTestRunner(verbosity=0, stream=io.StringIO()).run(unittest.TestSuite([P('test_t')]))
for _, e in r.failures + r.errors: say(e[-400:])
