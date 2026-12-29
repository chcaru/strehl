"""Round seven: the second try of the two renames, and what stands in recipe/ wherever it ends. TREE_OF names another tree."""
import importlib.util, sys; s = importlib.util.spec_from_file_location('r5', r'G:\strehl-work\tb-review-stackrecipe\r5-probes.py'); R = importlib.util.module_from_spec(s); s.loader.exec_module(R)
import os, time, threading, contextlib, _winapi, shutil
from pathlib import Path
from unittest import mock
lay, look, tell, tried = R.lay, R.look, R.tell, R.tried
def stands(s):
    r = s / 'recipe'
    return 'no recipe/' if not r.is_dir() else sorted(('.part-' + f'({len(os.listdir(p))} files)' if p.name.startswith('.part-') else p.name + (f'({len(os.listdir(p))} files)' if p.is_dir() else '')) for p in r.iterdir())
class Cut(BaseException): pass
class P(R.P):
    def go(self, s, name='mix'): return tried(lay.lay, s, self.laid_out(), name, look.snapshot(s), self.base / 'kept')
    def say(self, what, s, before, got): 
        d = [x for x in look.differs(before, look.snapshot(s)) if not x.startswith('recipe')]
        tell(what, (stands(s), 'time old' if s.stat().st_mtime_ns == int(R.OLD * 1e9) else 'TIME NEW', 'else: ' + (str(d) if d else 'as it was'), got[:170]))
    def test_1_told_no_but_done(self):
        for which in (lay.MARK, 'mix'):
            for code in (5, 32):
                s = self.twin(f'a{which[0]}{code}'); before = look.snapshot(s); real, n = os.rename, []
                def ren(a, b):
                    if Path(b).name == which: n.append(1)
                    real(a, b)
                    if Path(b).name == which and len(n) == 1: raise OSError(13, 'told no, but done', str(a), code)
                with mock.patch.object(os, 'rename', ren): got = self.go(s)
                self.say(f'1 the rename to {which} is done, but told as error {code}; tries {len(n)}', s, before, got)
                self.say('   the next: take_back, then the same name again', s, before, tried(lay.take_back, s) + ' / ' + self.go(s)[:80])
    def test_2_a_target_comes(self):
        for which, kind in (('mix', 'folder'), ('mix', 'full folder'), ('mix', 'file'), (lay.MARK, 'file'), (lay.MARK, 'folder')):
            s = self.twin(f'b{which[0]}{kind[:4].strip()}{len(kind)}'); before = look.snapshot(s); real, n = os.rename, []
            def ren(a, b):
                if Path(b).name == which:
                    n.append(1)
                    if len(n) == 1: raise PermissionError(13, 'held', str(a), 5)
                    if len(n) == 2:
                        Path(b).write_bytes(b'somebody') if kind == 'file' else Path(b).mkdir()
                        if 'full' in kind: (Path(b) / 'his.txt').write_bytes(b'his')
                real(a, b)
            with mock.patch.object(os, 'rename', ren): got = self.go(s)
            t = s / 'recipe' / which; his = t.read_bytes() if t.is_file() else os.listdir(t) if t.is_dir() else 'GONE'
            self.say(f'2 a {kind} comes to {which} between two tries; tries {len(n)}; his: {str(his)[:30]}', s, before, got)
    def test_3_a_shot_comes_while_it_waits(self):
        s = self.twin('c'); before = look.snapshot(s); real, n = os.rename, []
        def ren(a, b):
            if Path(b).name == 'mix':
                n.append(1)
                if len(n) < 9: 
                    if len(n) == 4: (s / 'late.ARW').write_bytes(b'x')
                    raise PermissionError(13, 'held', str(a), 32)
            real(a, b)
        with mock.patch.object(os, 'rename', ren): got = self.go(s)
        self.say(f'3 a shot comes while it waits; tries {len(n)}', s, before, got)
    def test_4_ended_by_force(self):
        """The hand that cleans is taken away and the step after which it ends raises: what stands then is what an end by force leaves."""
        points = ['before recipe/', 'recipe/ made', 'its time given', 'part made', 'list half', 'list', 'files half', 'files', 'before MARK', 'while MARK waits', 'MARK named', 'while the last waits', 'named', 'before the time']
        for at in points:
            s = self.twin('d' + str(points.index(at))); before = look.snapshot(s); real, new, tm, n, nw = os.rename, lay._new, lay._time, [], []
            mk = Path.mkdir
            def mkdir(p, *a, **k):
                inside = p.name == 'recipe' and p.parent == s; part = p.name.startswith('.part-')
                if at == 'before recipe/' and inside: raise Cut
                mk(p, *a, **k)
                if at == 'recipe/ made' and inside or at == 'part made' and part: raise Cut
            def time_(*a): 
                tm(*a)
                if at == 'its time given': raise Cut
            def new_(to, src, wrote):
                nw.append(1)
                if at == 'list half' and len(nw) == 1 or at == 'files half' and len(nw) == 4: to.write_bytes(src.read()[:20]); raise Cut
                new(to, src, wrote)
                if at == 'list' and len(nw) == 1: raise Cut
            def ren(a, b):
                b_ = Path(b).name
                if b_ == lay.MARK and at in ('before MARK', 'files'): raise Cut
                if b_ == lay.MARK and at == 'while MARK waits' or b_ == 'mix' and at == 'while the last waits':
                    n.append(1)
                    if len(n) == 3: raise Cut
                    raise PermissionError(13, 'held', str(a), 5)
                real(a, b)
                if b_ == lay.MARK and at == 'MARK named' or b_ == 'mix' and at == 'named': raise Cut
            def settle(*a):
                raise Cut
            stage, snap = self.laid_out(), look.snapshot(s)
            with contextlib.ExitStack() as x:
                for o, m, f in ((os, 'rename', ren), (lay, '_new', new_), (lay, '_time', time_), (lay, '_back', lambda *a: []), (lay, '_settle', settle if at == 'before the time' else lambda *a: []), (Path, 'mkdir', mkdir)): x.enter_context(mock.patch.object(o, m, f))
                got = tried(lay.lay, s, stage, 'mix', snap, self.base / 'kept')
            self.say(f'4 ended by force: {at}', s, before, got[:12])
            self.say('     then take_back', s, before, tried(lay.take_back, s)); self.say('     then the same recipe again', s, before, self.go(s))
    def test_5_the_quick_look_has_a_window_of_its_own(self):
        s = self.twin('e'); before = look.snapshot(s); real, t = lay._settle, []
        def settle(*a):
            if a[2] == [] or True: (s / 'late.ARW').write_bytes(b'x')
            return real(*a)
        with mock.patch.object(lay, '_settle', settle): got = self.go(s)
        self.say('5 a shot comes after the quick look and before the time is set', s, before, got)
        b = look.snapshot(s, False); a = time.perf_counter(); [look.differs(b, look.snapshot(s, False), 'mix') for _ in range(5)]; tell(f'  how long that quick look takes, for {len(b)} names', f'{(time.perf_counter() - a) / 5 * 1000:.1f} ms')
    def test_6_a_reader_who_holds_on(self):
        for which, share in ((lay.MARK, 1), ('mix', 1), ('mix', 7)):
            s = self.twin(f'g{which[0]}{share}'); before = look.snapshot(s); real, held = os.rename, []
            def ren(a, b):
                if Path(b).name == which and not held: held.append(_winapi.CreateFile(str(a if Path(a).is_file() else Path(a) / 'recipe.toml'), 0x80000000, share, 0, 3, 0, 0))
                real(a, b)
            t = time.monotonic()
            with mock.patch.object(os, 'rename', ren): got = self.go(s)
            self.say(f'6 a reader holds a file for ever ({which}, share {share}); {time.monotonic() - t:.1f} s in all', s, before, got); _winapi.CloseHandle(held[0])
            self.say('     then take_back', s, before, tried(lay.take_back, s))
if __name__ == '__main__': R.unittest.main(argv=['x'] + [f'P.{n}' for n in dir(P) if n.startswith('test_') and n[5] in (sys.argv[1] if len(sys.argv) > 1 else '123456') and n in P.__dict__])
