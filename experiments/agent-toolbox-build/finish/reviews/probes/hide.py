import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
# hide.py: my own faults on the drawn animal of the author's test
import importlib.util, io, contextlib, unittest, numpy as np, tifffile, json, pathlib
sys.dont_write_bytecode = True
s = importlib.util.spec_from_file_location('t', r'C:\strehl-scratch\impl\wt\tb-review-finish\scripts\test-bench-remake.py'); t = importlib.util.module_from_spec(s); s.loader.exec_module(t); R = t.R
class Mine(t.Remake):
    def test_1_light_changed_by_a_row_that_says_nothing(self):
        for name, file, was, now in (('find', 'dust.py', "if sys.argv[1] == 'find':", "if sys.argv[1] == 'find':\n    m[300:320, 140:160] = [1, 0, 0]; np.save(D + 'up.npy', m)"),
                                     ('outline', 'edge.py', "np.save(D + 'alpha.npy', a)", "m[300:320, 140:160] = [1, 0, 0]; np.save(D + 'up.npy', m); np.save(D + 'alpha.npy', a)"),
                                     ('hair-inside', 'hair.py', "np.save(D + 'alpha.npy', a)", "a[300:320, 140:160] = 0; np.save(D + 'alpha.npy', a)")):
            with self.changed(file, was, now): got, said = self.make('hid-' + name)
            print('\nHIDDEN IN', name, '->', type(got).__name__, 'the red square:', t.laid(got)[310, 150] // 257 if isinstance(got, R.Remade) else str(got)[:200], 'warned:', 'NOT THOSE THAT MADE' in said, file=sys.stderr)
    def test_2_part_of_the_animal_gone(self):
        m = t.animal(); m[40:90] = 0; g = t.merge(self.top / 'headless', m); (self.folder / 'finish.toml').write_text(t.card(notes=self.notes + R.note_of(g)), 'utf-8')
        got, said = self.make('headless-out', g); print('\nHEAD GONE ->', type(got).__name__, str(got)[:300], file=sys.stderr)
    def test_3_take_a_source(self):
        m = t.animal(); m[120, 124] = .46; m[121, 125] = .46; g = t.merge(self.top / 'dirty2', m); (self.folder / 'finish.toml').write_text(t.card(notes=self.notes + R.note_of(g)), 'utf-8')
        for k in ({'let': {'crumb 124,120': 'x'}}, {'let': {'crumb 124,120': 'x'}, 'take': {'source 100,120': 'x'}}, {'let': {'crumb 124,120': 'x', 'source 118,120,30': 'x'}}, {'let': {'crumb 124,120': 'x', 'source 100,120': 'x'}}):
            got, said = self.make('dirty2-' + str(len(str(k))), g, **k); print('\nSOURCE', k, '->', type(got).__name__, str(got)[:900], file=sys.stderr)
    def test_4_a_crumb_that_grew(self):
        m = t.animal(); m[200 - 5:200 + 16, 180 - 16:180 + 6] = .6; g = t.merge(self.top / 'grown', m); (self.folder / 'finish.toml').write_text(t.card(notes=self.notes + R.note_of(g)), 'utf-8')
        got, said = self.make('grown-out', g); print('\nGROWN ->', type(got).__name__, str(got)[:700], file=sys.stderr)
        got, said = self.make('grown-out2', g, let={'place 180,200': 'x'}); print('\nGROWN let ->', type(got).__name__, str(got)[:700], file=sys.stderr)
    def test_5_the_source_has_something_new(self):
        m = t.animal(); m[116:125, 119:129] = [.4, .02, .02]; g = t.merge(self.top / 'redsource', m); (self.folder / 'finish.toml').write_text(t.card(notes=self.notes + R.note_of(g)), 'utf-8')
        got, said = self.make('redsource-out', g); print('\nRED THING IN THE SOURCE ->', type(got).__name__, str(got)[:500], t.laid(got)[120, 100] // 257 if isinstance(got, R.Remade) else '', file=sys.stderr)
l = unittest.TestSuite([Mine(n) for n in sorted(dir(Mine)) if n[:6] in sys.argv[1:]]); sys.argv; unittest.TextTestRunner(verbosity=0).run(l)
