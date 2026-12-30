"""python run.py doors.py <a checkout's scripts folder> [test names]: what the reader asked of round six beyond its own tests. It prints what it sees; made stacks only."""
import importlib.util
import json
import os
import pathlib
import sys
import time
import unittest
from unittest import mock

SCRIPTS = pathlib.Path(sys.argv[1]).resolve()
spec = importlib.util.spec_from_file_location('fills_test', SCRIPTS / 'test-bench-fills.py')
T = importlib.util.module_from_spec(spec)
sys.modules['fills_test'] = T
spec.loader.exec_module(T)
bench, fills, pace, render, whole = T.bench, T.fills, T.pace, T.render, T.whole
say = lambda *words: print('   ', *words, file=sys.__stdout__, flush=True)


class Doors(unittest.TestCase):
    locals().update({k: v for k, v in vars(T.Fills).items() if not k.startswith(('test_', '__'))})

    def all_files(self):
        return {str(p.relative_to(self.root)): (p.stat().st_mtime_ns, p.stat().st_size) for p in self.root.rglob('*')}

    def test_only_looking(self):
        """Every way of not saying --go: no program, no file written, made, named or deleted, no shot opened."""
        self.call = self.quiet_pc()
        self.stack_name = str(self.stack).lower()
        seen = []

        def hook(event, given):
            if event in ('subprocess.Popen', 'os.mkdir', 'os.rename', 'os.remove', 'os.rmdir', 'os.link', 'os.symlink', 'os.truncate', 'shutil.rmtree', '_winapi.CreateProcess', 'os.startfile'):
                seen.append((event, str(given[0])[:90]))
            elif event == 'open' and given and isinstance(given[0], (str, os.PathLike)):
                mode, flags = str(given[1] or ''), given[2] if isinstance(given[2], int) else 0
                if any(c in mode for c in 'wax+') or not given[1] and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT):
                    seen.append(('open to write', str(given[0])[-60:]))
                elif self.stack_name in str(given[0]).lower():
                    seen.append(('opened there', pathlib.Path(given[0]).name))
            elif event in ('os.scandir', 'os.listdir') and self.stack_name in str(given[0]).lower():
                seen.append(('the folder of the shots', 'listed'))
        before = self.all_files()
        for go in ((), [], '', None, False, 0, {}):
            for more in ({}, {'wait': True}, {'like': None, 'at': (400, 400), 'size': 16}, {'store': self.root / 'far/away'}, {'room_gb': 60}):
                seen.clear()
                T.W._planted[0] = hook
                try:
                    said, got, why = self.lane(go=go, **more)
                finally:
                    T.W._planted[0] = None
                changed = {k for k in self.all_files().items() ^ before.items()}
                reads = {('opened there', 'events.jsonl'), ('opened there', 'window.json'), ('the folder of the shots', 'listed')}      # the journal; and a made stack holds a window.json
                if set(seen) - reads or changed or got is not None or self.stacks():
                    say('NOT ONLY LOOKING', repr(go), list(more), sorted(set(seen)), changed, got, why[:120])
                elif go == ():
                    say('only looked', list(more), 'and read of the stack', sorted({b for _, b in seen}), '| refused:' if why else '| said:', (why or said.splitlines()[-1])[:150])
        self.assertEqual(self.stacks(), [])

    def test_what_a_refusal_says(self):
        """The words, for a reader to judge."""
        def words(call, seconds=40):
            out = ''
            try:
                out, got = self.wait_for(call, 1.5)
            except Exception as why:
                out = f'{type(why).__name__}: {why}'
            return ' '.join(out.split())[-620:]
        for name, room, env, files in (('30 GB, a lock folder', 30., {}, {}), ('36 GB, looking on', 36., {}, {}), ('46 GB and a floor of 50', 46., {}, {'floor.txt': '50'}),
                                       ('named 34', 60., {'BENCH_ROOM_GB': '34'}, {}), ('the list, and work', 60., {}, {'beside.txt': 'planted-work'}), ('no lock folder, 30 GB', 30., {'BENCH_LOCKS': ''}, {})):
            for f, text in files.items():
                (self.locks / f).write_text(text)
            with mock.patch.dict(os.environ, env), mock.patch.object(pace, 'room', lambda: (room, 200.)):
                say(f'[{name}]', words(self.window))
            for f in files:
                (self.locks / f).unlink()
        self.assertEqual(self.stacks(), [])

    def test_the_pace_never_changes_under_way(self):
        """The room rises to 200 and falls to 36 while the job runs; and the caller asked for the sparing pace with 200 GB of room."""
        for name, before, after, switches in (('room rises', 38., 200., {}), ('sparing asked, much room', 200., 200., T.SPARING), ('one switch asked', 200., 200., {'STREHL_PYRAMID_WORKERS': '1'}),
                                              ('room falls to 36', 200., 36., {})):
            self.forget()
            x = 8 + 16 * len(self.stacks())
            now = lambda t: after if list(self.engine.glob('running-stack-*')) else before
            said, got, _ = self.on_a_clock(lambda: self.window(x, switches=switches), 4000, now)
            its = [{k[7:]: v for k, v in env.items() if k in T.FULL} for _, env in self.seen()]
            say(f'[{name}]', 'engine calls', len(its), 'the last had', its[-1] if its else None)

    def test_broken_rows(self):
        """Rows that are half written, from another program, of another form or nonsense: does a forecast come, and which."""
        kind = whole.kind_of('fill', self.program, T.SPARING, (16,))
        good = {'kind': kind, 'short': None, 'when': 'x', 'private_gb': 29.84, 'minutes': 1.9, 'ended': ''}
        self.row(arguments=(16,))
        file, = self.locks.glob('measured/*.jsonl')
        rows = {'the good one': json.dumps(good), 'cut in the middle': json.dumps(good)[:70], 'two in one line': json.dumps(good) * 2, 'figures as words': json.dumps(good | {'private_gb': '29.84'}),
                'minutes as words': json.dumps(good | {'minutes': '1.9'}), 'no minutes': json.dumps({k: v for k, v in good.items() if k != 'minutes'}), 'a list': '[1, 2]', 'null': 'null',
                'NaN': json.dumps(good | {'private_gb': float('nan')}), 'minus': json.dumps(good | {'private_gb': -3}), 'true': json.dumps(good | {'private_gb': True}),
                'another program': json.dumps(good | {'kind': kind | {'program': 'ab' * 8}, 'private_gb': 5.}), 'a kind without a job': json.dumps(good | {'kind': {}}),
                'a kind that is a word': json.dumps(good | {'kind': 'fill'}), 'how as a word': json.dumps(good | {'kind': kind | {'how': 'x'}}), 'zero bytes': '\0' * 300,
                'arguments empty': json.dumps(good | {'kind': kind | {'arguments': []}}), 'a size as words': json.dumps(good | {'kind': kind | {'arguments': ['big']}}),
                'no pace named, 45 GB': json.dumps(good | {'kind': kind | {'how': [''] * 4}, 'private_gb': 45.}), 'a pace in words': json.dumps(good | {'kind': kind | {'how': [kind['how'][0], 'a', 'b', 'c']}}),
                'a pace of nan and inf': json.dumps(good | {'kind': kind | {'how': [kind['how'][0], 'nan', 'inf', '1']}}), 'a pace of numbers': json.dumps(good | {'kind': kind | {'how': [kind['how'][0], 4, 2048, 2]}}),
                '60 GB, another stack': None}
        for name, row in rows.items():
            for p in self.locks.glob('measured/*'):
                p.unlink()
            (file if row is not None else file.with_name('f' * 24 + '.jsonl')).write_text((row if row is not None else json.dumps(good | {'private_gb': 60.})) + '\n')
            try:
                c = self.told()
                say(f'[{name}]', [round(v.private, 2) for v in (c, *c.slower)], 'least', [round(v.least, 2) for v in (c, *c.slower)], *(n[:90] for n in c.notes))
            except Exception as why:
                say(f'[{name}]', 'NO FORECAST:', type(why).__name__, str(why)[:140])

    def test_a_lock_folder_behind_a_link(self):
        """One lock folder by two names, and a floor that lies behind a hard link; and `measured` that is a junction into a folder of shots."""
        one, seen = self.rig()
        before = seen()
        far = self.link(self.root / 'locks-by-another-name', self.locks)
        (self.locks / 'floor.txt').write_text('35')
        with mock.patch.dict(os.environ, BENCH_LOCKS=str(far)):
            say('floor by the other name', whole.floor(), '| a fill:', self.wait_for(self.window)[1] is not None)
        two = [self.child(T.W.WINDOW, self.shots, 40 + 32 * k, BENCH_LOCKS=str(at)) for k, at in enumerate((self.locks, far))]
        self.done(*two)
        say('two whole jobs at once by the two names; who ran beside whom:', [b for _, b in self.stacks()])
        T.shutil.rmtree(self.locks / 'measured', ignore_errors=True)
        self.link(self.locks / 'measured', one)
        said = ''
        try:
            said = self.wait_for(lambda: self.window(136))[0]
        except Exception as why:
            said = f'{type(why).__name__}: {why}'
        say('measured is a junction to shots:', ' '.join(said.split())[-260:], '| among the shots all is as it was:', seen() == before)
        self.assertEqual(seen(), before)

    def test_two_starts_within_one_look(self):
        """Six pairs, let go at one moment: different places, half of them with no lock folder at all. No two engines ran at once."""
        for k in range(6):
            go = self.root / f'go-{k}'
            (self.engine / 'slow').write_text('.3')
            two = [self.child(f'while not os.path.exists({str(go)!r}): time.sleep(.002)\n' + T.W.WINDOW, self.shots, 8 + 48 * k + 16 * j, **({'BENCH_LOCKS': ''} if k % 2 and j else {})) for j in range(2)]
            time.sleep(1.5)
            go.touch()
            self.done(*two)
        rows = sorted((float(p.read_text().split()[0]), p.read_text().split()[1:]) for p in self.engine.glob('stack-*.txt'))
        say(len(rows), 'engines ran; beside another:', sum(any('stack' in n for n in b) for _, b in rows))

    def test_a_figure_too_low_in_the_look(self):
        """The stack took 36 GB once at the sparing pace. Does the look know it, or only the fill?"""
        self.call = self.quiet_pc()
        self.row(36., stack=self.stack, arguments=(16,))
        with mock.patch.object(pace, 'room', lambda: (38., 200.)):
            said, got, why = self.lane(go=())
        real = whole.foretell(self.stack, bench.RENDER, 'fill', self.program, (16,))
        say('the look:', next((x for x in said.splitlines() if x.startswith('the look')), '')[:170], '| refused' if why else '| nothing against it')
        say('the stack itself asks at the least', [round(c.least, 1) for c in (real, *real.slower)])

    def test_a_heavy_stack_by_the_sparing_pace(self):
        """This stack, or another by the same program, took so much at the SPARING pace. What does the bench expect of the full one, and which does it choose?"""
        for who in ('this stack', 'another stack'):
            for gb in (29.84, 31.9, 32.5, 33.5):
                self.forget()
                self.row(gb, stack=None if who == 'this stack' else (self.root / 'others' if (self.root / 'others').exists() else self.another()), arguments=(16,))
                c = self.told()
                say(f'[{who}, {gb} at the sparing pace]', [round(v.private, 2) for v in (c, *c.slower)], 'with 38 GB, after half an hour:', T.begins(c, 38., (0, 60), 0))

    def test_a_light_stack_measured_at_full(self):
        """B6 says that the full pace is taken only where it may start at once. A stack that took 28 GB at full, and was never measured sparing."""
        self.row(28., T.FULL, arguments=(16,))
        c = self.told()
        for room in (33., 34., 36., 41., 44.):
            say(room, 'GB:', T.begins(c, room, (0, 60), 0))

    def test_a_heavy_stack_by_the_full_pace(self):
        """The other way round: so much was taken at the FULL pace, and the sparing one was never tried. By the first fills that takes about 1 GB less."""
        import json
        for tier in ('base', 'highlight'):
            for who in ('this stack', 'another stack'):
                for gb in (24., 26., 28., 31., 34., 36.):
                    self.forget()
                    name = f'{tier} {who} {gb:g}'
                    mine = self.another(name)
                    (mine / 'events.jsonl').write_text(''.join(json.dumps({'event': 'plane', 'data': {'tier': t, 'response': {'files': [{'plane': k}]}}}) + '\n' for k, t in enumerate(('base', tier))))
                    its = mine if who == 'this stack' else self.another(name + ' too')
                    (its / 'events.jsonl').write_bytes((mine / 'events.jsonl').read_bytes())
                    self.row(gb, T.FULL, stack=its, arguments=(16,))
                    c = self.told(stack=mine)
                    low = next(((r, *got) for r in range(24, 50) if (got := T.begins(c, r + .5, (0, 60), 0))), None)
                    say(f'[{"with" if tier == "highlight" else "without"} shorter exposures, {who}, {gb:g} at the full pace]', [round(v.private, 2) for v in (c, *c.slower)],
                        'least', [round(v.least, 1) for v in (c, *c.slower)], 'starts from', low)


if __name__ == '__main__':
    sys.argv = [sys.argv[0], *('Doors.' + n for n in sys.argv[2:])]
    unittest.main(verbosity=1)
