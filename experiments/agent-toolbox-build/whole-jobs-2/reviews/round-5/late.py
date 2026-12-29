"""Shots come into the store while the call waits for its turn: with TREE as the head, and with the second look taken away"""
from base import *
class Late(T.Whole):
    def runTest(self):
        real = pace.whole
        for how in ('small', 'whole'):
            at = self.root / 'captures' / how; at.mkdir(parents=True)
            turn = pace.take
            def come(*a, **k):
                (at / 'made-0.ARW').write_bytes(b'x'); return turn(*a, **k)
            was = []
            with mock.patch.object(pace, 'take', come), mock.patch.object(bench, 'HEAVY', 10 if how == 'whole' else 1e12):
                try: self.wait_for(lambda: self.window(store=at)); said = 'filled'
                except Exception as e: said = type(e).__name__ + ' ' + str(e)[-90:]
            say(how, '|', said, '| there now:', sorted(p.name for p in at.iterdir()), '| engines:', len(self.stacks()))
r = unittest.TestResult(); Late().run(r); say(*[e[1][-300:] for e in r.errors + r.failures])


class LateRender(T.Whole):
    """The same for a render: into the folder that is named as its own."""
    def runTest(self):
        program, starts = self.maker(); at = self.root / 'captures/two'; at.mkdir(parents=True); turn = pace.take
        def come(*a, **k):
            (at / 'made-0.ARW').write_bytes(b'x'); return turn(*a, **k)
        with mock.patch.object(pace, 'take', come):
            try: self.wait_for(lambda: render.fold(self.shots, program=program, out=at)); said = 'rendered'
            except Exception as e: said = type(e).__name__ + ' ' + str(e)[-90:]
        say('render |', said, '| there now:', sorted(p.name[:12] for p in at.iterdir()), '| engines:', starts())
r = unittest.TestResult(); LateRender().run(r); say(*[e[1][-300:] for e in r.errors + r.failures])
