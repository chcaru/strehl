"""A whole job where memory is short: the forecast by pace, the sparing pace, what the keeper of the PC wrote down, and `fills.fill`.

Run: python scripts/test-bench-fills.py. No strehl, no graphics card, no capture and no real lock folder, as in test-bench-whole.py, whose
made-up engine and planted clock are used here. The lines A to H, and what each must catch, were written before the first run:
experiments/agent-toolbox-build/whole-jobs-2/lines-6.md.
"""
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import shutil
import sys
import time
import types
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('test_bench_whole', HERE / 'test-bench-whole.py')
W = importlib.util.module_from_spec(spec)
sys.modules['test_bench_whole'] = W
spec.loader.exec_module(W)
from bench import fills, pace, render, whole                                                       # noqa: E402
bench, LONG, psutil = W.bench, W.LONG, W.psutil

MARK = '[STREHL_SITE_LIFT_DETAIL]'
FULL, SPARING = {'STREHL_DECODE_THREADS': '4', 'STREHL_READ_AHEAD_MB': '2048', 'STREHL_PYRAMID_WORKERS': '2'}, {
    'STREHL_DECODE_THREADS': '3', 'STREHL_READ_AHEAD_MB': '512', 'STREHL_PYRAMID_WORKERS': '1'}
# What a job truly takes stands here and never comes from the code. GB at the peak, MEASURED or with the 2 GB between runs (lines-6.md, B).
TRUE = {'sparing': (29.8, 31.8), 'full': (30.8, 32.8, 33.8)}
# The first real fill by the sparing pace, a figure each ten seconds, with its peak where it came. MEASURED on 2026-12-29.
SHAPE = [v / 29.84 for v in (25.7, 24.4, 26.5, 26.1, 26.6, 27.2, 29.84, 25.9, 10.3, 12.7, 12.7, 12.7)]
# From the first instant under 3 GB to the memory's return: half a second between two looks, and the longest of ten ends of an engine of 0.7 to 1.7 GB, MEASURED
# with the true program (lines-6.md, B8). A real fill holds 30 GB. How the end grew with the size gives 2.3 seconds for that, DERIVED and never measured:
# whole-jobs-2/bursts.py prints that too, and it is worse.
GUARD_S, RECKONED_S = .5 + .14, .5 + 2.3
FAST = 11.8 / 2                                 # GB a second: the fastest that other programs were seen to take memory, whole-jobs-2/room-trace.txt.gz
SLOW = 3 / (GUARD_S + 2)
# What other programs do: GB, seconds from one burst to the next. The last comes once, 20 minutes after the wait began at the latest.
BURSTS = {'4 GB each 3 minutes': (4, 180), '4 GB each 7 minutes': (4, 420), '8 GB each 7 minutes': (8, 420), '4 GB each 12 minutes': (4, 720), '8 GB each 12 minutes': (8, 720),
          '4 GB each 20 minutes': (4, 1200), '8 GB each 20 minutes': (8, 1200), '8 GB each 45 minutes': (8, 2700), '4 GB once': (4, 0),
          '11.8 GB each 7 minutes': (11.8, 420), '11.8 GB each 20 minutes': (11.8, 1200), '11.8 GB each 45 minutes': (11.8, 2700)}
UNSEEN = '8 GB each 45 minutes', '11.8 GB each 45 minutes'       # no half hour of looking on sees these


def taken(burst, speed, t, phase):
    """GB that others hold at the second `t`: a burst is there for a minute, and comes at this speed, in GB a second."""
    gb, period = burst
    at = (t + phase) % period if period else t + phase - 1200
    return max(0., min(gb, at * speed if speed else gb)) if 0 <= at < 60 else 0.


def plays(room, burst, speed, start, phase, peak, guard=GUARD_S, minutes=1.9):
    """(did the guard end the job, was another program left under 0) of a job that starts at this second and takes this much at its peak."""
    ended = None
    for k in range(int(minutes * 600)):
        t = k / 10
        if ended is not None and t > ended + guard:
            break
        left = room - peak * SHAPE[min(int(t * 1.9 / minutes) // 10, len(SHAPE) - 1)] - taken(burst, speed, start + t, phase)
        if left < 0:
            return True, True
        if left < 3 and ended is None:
            ended = t
    return ended is not None, False


def begins(cost, room, burst, phase, until=None, step=5):
    """(the second at which a job with this forecast starts, at which pace), by the rule of the bench on a planted clock; None where it does not."""
    at, near = [0.], 0
    pace._forget()
    s, lowest = pace.Steady(cost), whole.floor()                                    # the keeper's file is read once, and not at each of a million looks
    with mock.patch.object(pace.time, 'monotonic', lambda: at[0]), mock.patch.object(pace, 'room', lambda: (room - taken(burst, 0, at[0], phase), 200.)), \
            mock.patch.object(whole, 'floor', lambda root=None: lowest), mock.patch.object(whole, 'beside', lambda root=None: ()), mock.patch.object(pace, 'available', lambda: 64.):
        while at[0] < (until or 1900 + 2 * (burst[1] or 1200)):
            at[0] += step
            s.look()
            near = 0 if s.short() else near + 1
            if near == 3:
                return at[0], 'sparing' if s.cost.pace == SPARING else 'full'
    return None


class Fills(unittest.TestCase):
    locals().update({k: v for k, v in vars(W.Whole).items() if not k.startswith(('test_', '__')) and k != 'setUp'})

    def setUp(self):
        W.Whole.setUp(self)
        one = mock.patch.object(pace, 'ONE', 'strehl-bench-test-' + self.root.name)      # not the PC's own: a real job may run now
        one.start()
        self.addCleanup(one.stop)
        self.old = self.program
        self.program = self.old.with_name('strehl-marked' + self.old.suffix)            # the same engine, and its text holds the mark of the cuts
        self.program.write_text(self.old.read_text() + ('@rem ' if os.name == 'nt' else '# ') + MARK + '\n')
        self.program.chmod(0o755)
        os.environ['BENCH_PROGRAM'] = str(self.program)

    def told(self, settings=None, program=None, stack=None, job='fill', arguments=(16,)):
        return whole.foretell(stack or self.shots, settings, job, program or self.program, arguments)

    def costs(self, *given, **named):
        c = self.told(*given, **named)
        return [round(v.private, 2) for v in (c, *c.slower)]

    def forget(self):
        """What the made-up engine took would be the next forecast, and it takes next to nothing."""
        shutil.rmtree(self.locks / 'measured', ignore_errors=True)

    def another(self, name='others'):
        """Another stack, of the same kind."""
        at = self.root / name
        shutil.copytree(self.shots, at)
        (at / 'made-7.ARW').write_bytes(name.encode())
        return at

    def seen(self, words='stack'):
        """The words and the switches that the made-up engine was handed, call by call."""
        out = [json.loads(p.read_text()) for p in sorted(self.engine.glob('seen-*.json'), key=lambda p: int(p.name.split('-')[1]))]
        return [(its['words'], {k: v for k, v in its['env'].items() if k.startswith('STREHL_')}) for its in out if its['words'][0] == words]

    def row(self, gb=29.84, at=SPARING, stack=None, program=None, job='fill', arguments=(800,), ended='', **more):
        """What a run of this kind took, written down as the bench does it."""
        stack = stack or self.shots
        whole.learn(stack, whole.kind_of(job, program or self.program, at | more, arguments), {'private_gb': gb, 'minutes': 1.9, 'ended': ended})

    # ---- A. the forecast ----------------------------------------------------------------------------------------

    def test_a1_a_forecast_holds_the_greatest_measured_peak_and_two_more(self):
        full, sparing = self.costs()
        self.assertGreaterEqual(sparing, 29.8 + 2)
        self.assertGreaterEqual(full, 33.8)
        self.assertLessEqual((full, sparing), (34., 34.))
        self.assertEqual((full, sparing), (34., 32.))
        # Every other kind has main's figure at each pace, so there is no lesser pace to go to.
        self.assertEqual(self.costs({'STREHL_PYRAMID_PITS': 'two-reads'}), [40.])
        self.assertEqual(self.costs({'STREHL_GPU_FOLD': 'off'}), [34.])
        self.assertEqual(self.costs({'STREHL_GPU_FOLD': 'auto'}), [34., 32.])
        rows = [{'event': 'plane', 'data': {'tier': t, 'response': {'files': [{'plane': k}]}}} for k, t in enumerate(('base', 'base'))]
        (self.shots / 'events.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
        self.assertEqual((self.costs(), self.costs({'STREHL_PYRAMID_PITS': 'two-reads'})), ([24.], [30.]))
        for named in (SPARING, SPARING | {'STREHL_DECODE_THREADS': '2'}):                # the least pace has the sparing one's figure
            (self.shots / 'events.jsonl').unlink(missing_ok=True)
            self.assertEqual(self.costs(named), [32.])

    def test_a2_a_program_without_the_mark_has_the_old_figures(self):
        self.assertEqual((whole.has_cuts(self.program), whole.has_cuts(self.old), whole.has_cuts(self.root / 'none')), (True, False, False))
        for settings, gb in ((None, 34.), (SPARING, 34.), ({'STREHL_DECODE_THREADS': '16'}, 34.), ({'STREHL_PYRAMID_PITS': 'two-reads'}, 40.)):
            c = self.told(settings, self.old)
            self.assertEqual((c.private, c.room, c.least, c.slower, c.proven), (gb, gb + 15, gb + 3, (), True))
        full = self.told()                                                              # nobody has measured this program: never at once under 49
        sparing, = full.slower
        self.assertEqual((full.room, sparing.room, sparing.least, sparing.proven), (49., 49., 37., False))
        self.row()
        self.assertEqual([round(v, 2) for v in self.told().slower[0][3:4] + (self.told().slower[0].least,)], [31.84, 34.84])
        self.assertTrue(self.told().slower[0].proven)
        self.assertEqual((self.told().room, round(self.told().slower[0].room, 2)), (49., 46.84))

    def test_a2_only_a_stack_measured_at_its_pace_starts_with_less(self):
        """35 GB for the stack, the program and the pace that a run was measured with, and 49 and 37 for every other one."""
        figures = lambda c: tuple(round(v, 2) for v in (c.private, c.room, c.least))
        far, plain = self.another(), ['--merge', 'pyramid', '--srgb']
        self.row(stack=far)
        self.assertEqual([figures(c) for c in (self.told(stack=far).slower[0], self.told().slower[0], self.told())], [(31.84, 46.84, 34.84), (32., 49., 37.), (34., 49., 37.)])
        self.assertTrue(self.told().slower[0].proven)                                   # somebody measured the program at this pace, and that is all
        third = self.program.with_name('strehl-third' + self.old.suffix)
        third.write_text(self.program.read_text() + 'rem another\n')
        for name, row in (('another program', dict(program=third)), ('a smaller place', dict(arguments=(8,))), ('a part', dict(job='render', arguments=[*plain, '--limit', '90'])),
                          ('one that was ended', dict(ended='ended')), ('another pace', dict(at=SPARING | {'STREHL_DECODE_THREADS': '2'}))):
            self.forget()
            self.row(**row)
            with self.subTest(name):
                self.assertEqual(figures(self.told().slower[0]), (32., 49., 37.))
        self.assertEqual(figures(self.told(SPARING | {'STREHL_DECODE_THREADS': '2'})), (31.84, 46.84, 34.84))
        self.forget()
        self.row(30.8, FULL)                                                            # measured at the full pace alone: it starts at that, as on main
        self.assertEqual((figures(self.told()), self.told().slower), ((32.8, 47.8, 35.8), ()))
        self.assertEqual(figures(self.told(SPARING)), (32., 49., 37.))
        self.row()                                                                      # and at both
        self.assertEqual([figures(c) for c in (self.told(), *self.told().slower)], [(32.8, 47.8, 35.8), (31.84, 46.84, 34.84)])
        for value in ('35', '36'):                                                      # a person may name less, and vouches for it
            with mock.patch.dict(os.environ, BENCH_ROOM_GB=value), mock.patch.object(pace, 'room', lambda: (float(value), 200.)):
                self.assertEqual(pace.Steady(self.told(stack=self.another(f'n{value}'))).short(), '')

    def test_a3_a_measured_peak_keeps_its_two_gb(self):
        self.row()
        self.assertEqual(self.costs(), [34., 31.84])
        self.row(31.9)                                                                  # over what the table says
        self.assertEqual(self.costs(), [35.9, 33.9])                                    # and the full pace takes 2 more than the sparing one, by the table
        self.row(31., FULL)
        self.assertEqual(self.costs(), [33.9, 33.9])                                    # it was measured, but takes no less than the sparing one did
        self.forget()
        self.row(29.84, FULL)
        self.assertEqual(self.costs()[0], 31.84)
        some = ['--merge', 'pyramid', '--srgb', '--limit', '90']                         # it speaks for no other job, and for itself all the same
        self.row(33., job='render', arguments=some)
        self.assertEqual(self.costs(SPARING, job='render', arguments=some), [35.])

    def test_a4_a_greedy_run_raises_the_forecast_of_all_and_none_lowers_it(self):
        far = self.another()
        self.row(35.7, FULL)
        for stack in (self.shots, far):
            full, sparing = self.costs(stack=stack)
            self.assertEqual((full, sparing), (37.7, 35.7))                              # less what the table puts between the paces
        self.assertIn('Another run of this program raised that figure', whole.words(self.told(stack=far)))
        self.assertNotIn('Another run', whole.words(self.told()))
        self.assertEqual(self.costs(program=self.old), [34.])                           # another program's row
        third = self.program.with_name('strehl-third' + self.old.suffix)
        third.write_text(self.program.read_text() + 'rem another\n')
        self.assertEqual(self.costs(program=third), [34., 32.])
        self.row(20., SPARING, stack=self.another('third'))                             # no row of another stack lowers
        self.assertEqual(self.costs(stack=far)[1], 35.7)
        self.forget()
        self.row(20., SPARING, stack=self.root / 'third')
        self.assertEqual(self.costs(stack=far)[1], 32.)

    def journal(self, stack, *tiers):
        (stack / 'events.jsonl').write_text(''.join(json.dumps({'event': 'plane', 'data': {'tier': t, 'response': {'files': [{'plane': k}]}}}) + '\n' for k, t in enumerate(tiers)))

    def test_a4_a_stack_that_was_heavy_at_the_full_pace(self):
        """31 GB at the full pace, without shorter exposures. The sparing one was offered with the table's 24 and started from 27 GB, though it saves about 1.
        With shorter exposures and 36 GB it started from 37, where main waits for 41. Found by the reader."""
        far = self.another()
        for gb in (26., 28., 31., 34., 36.):                                            # the table knows nothing that the sparing pace saves there: it falls away
            for stack in (self.shots, far):
                self.journal(stack, 'base', 'base')
            self.forget()
            self.row(gb, FULL)
            for stack in (self.shots, far):
                c = self.told(stack=stack)
                with self.subTest('without', gb=gb, stack=stack.name):
                    self.assertEqual([round(v.private, 2) for v in (c, *c.slower)], [gb + 2])
                    self.assertEqual([begins(c, gb + room, (0, 60), 0) is None for room in (1., 4.9, 5.)], [True, True, False])
                    self.assertEqual(self.costs(SPARING, stack=stack), [gb + 2])         # nor is it told less to who names that pace
            self.row(25., SPARING)                                                      # one lean run at the sparing pace does not undo it
            self.assertEqual((self.costs(), self.costs(SPARING)), ([gb + 2], [gb + 2]))
        for stack in (self.shots, far):
            (stack / 'events.jsonl').unlink()
        self.forget()
        self.row(36., FULL, STREHL_GPU_FOLD='off')                                      # the processor's says nothing of the card's
        self.assertEqual(self.costs(), [34., 32.])
        mixed = SPARING | {'STREHL_READ_AHEAD_MB': '2048'}                              # the table has the full one's figure for it
        for rows, mine, others in (([(30.8, FULL, '')], [32.8], [34., 32.]), ([(33.5, FULL, '')], [35.5, 33.5], [35.5, 33.5]), ([(36., FULL, '')], [38., 36.], [38., 36.]),
                                   ([(36., mixed, '')], [38., 36.], [38., 36.]), ([(36., FULL, 'ended')], [36., 34.], [36., 34.]), ([(36., FULL, ''), (29.84, SPARING, '')], [38., 36.], [38., 36.]),
                                   # One that was ended had come so far, and that counts beside a good run too.
                                   ([(29.84, SPARING, ''), (36., FULL, 'ended')], [36., 34.], [36., 34.])):
            self.forget()
            for gb, at, ended in rows:
                self.row(gb, at, ended=ended)
            with self.subTest('with', rows=[(gb, *at.values()) for gb, at, _ in rows]):
                self.assertEqual([[round(v, 2) for v in self.costs(stack=stack)] for stack in (self.shots, far)], [mine, others])
                if mine == [38., 36.]:
                    self.assertEqual([(got := begins(self.told(), room, (0, 60), 0)) and got[1] for room in (37., 38.9, 39.)], [None, None, 'sparing'])

    def test_a4_a_heavy_stack_is_not_sent_to_the_full_pace(self):
        """32.5 GB at the sparing pace, of this stack or of another. That forecast went over the full one's 34, the sparing pace fell away, and the job started full."""
        far, some = self.another(), ['--merge', 'pyramid', '--srgb', '--limit', '90']
        self.row(32.5)
        for stack in (self.shots, far):
            c = self.told(stack=stack)
            self.assertEqual([(round(v.private, 2), round(v.least, 2)) for v in (c, *c.slower)], [(36.5, 39.5), (34.5, 37.5)])
            self.assertEqual([(got := begins(c, room, (0, 60), 0)) and got[1] for room in (37., 38., 50., 52.)], [None, 'sparing', 'sparing', 'full'])
        for told in (self.told(FULL), self.told(FULL | {'STREHL_DECODE_THREADS': '8'})):   # a pace that somebody names is told of it too
            self.assertEqual((told.private >= 36.5, told.slower), (True, ()))
        (self.shots / 'events.jsonl').write_text(json.dumps({'event': 'plane', 'data': {'tier': 'highlight', 'response': {'files': [{'plane': 1}]}}}) + '\n')
        self.assertEqual(self.costs(), [36.5, 34.5])                                    # the journal came later than the run: it is the same stack
        (self.shots / 'events.jsonl').unlink()
        self.forget()
        self.row(32.5, job='render', arguments=some)                                    # a job of its own arguments
        self.assertEqual(self.costs(job='render', arguments=some), [36.5, 34.5])
        self.forget()
        for full in (33.5, 30.5):
            self.row(full, FULL)
            self.row(32.5)                                                              # as much, or more: the sparing pace stays
            self.assertEqual([round(v, 2) for v in self.costs()], [max(full, 32.5) + 2, 34.5])
            self.forget()

    def test_a4_what_a_lesser_pace_took_counts_for_the_fuller(self):
        """A stack that took 36.6 GB at the sparing pace. The full one was forecast 34 for it, the sparing one fell away as no lesser one, and the job started
        at the full pace with 37."""
        far = self.another()
        self.row(36.6)
        for stack, starts in ((self.shots, 41.6), (far, 41.6)):
            c = self.told(stack=stack)
            self.assertEqual([round(v.private, 2) for v in (c, *c.slower)], [40.6, 38.6])
            self.assertEqual([round(pace._least(v), 2) for v in (c, *c.slower)], [43.6, starts])
            self.assertEqual([begins(c, room, (0, 60), 0) is None for room in (37., 41., 42.)], [True, True, False])
        self.assertEqual([round(v, 2) for v in self.costs(SPARING | {'STREHL_DECODE_THREADS': '2'})], [38.6])      # the table puts nothing between the sparing pace and the least
        self.row(30.8, FULL)
        self.assertEqual(self.costs(), [38.6, 38.6])                                    # one lean run at the full pace does not undo it, and the sparing one stays
        self.assertEqual(self.costs(job='render', arguments=['--merge', 'pyramid', '--srgb', '--limit', '8'])[0], 40.6)

    def test_a4_shorter_exposures_say_nothing_of_a_stack_without(self):
        """Nor the other way round. A run of the one kind raises only its own kind."""
        some = {name: self.another(name) for name in ('with', 'with too', 'without', 'without too')}
        for name, at in some.items():
            self.journal(at, 'base', 'highlight' if 'without' not in name else 'base')
        costs = lambda: [self.costs(stack=some[name]) for name in ('with too', 'without too')]
        self.assertEqual(costs(), [[34., 32.], [24.]])
        for name, gives in (('with', [[38., 36.], [24.]]), ('without', [[34., 32.], [38.]])):
            self.row(36., FULL, stack=some[name])
            with self.subTest(name):
                self.assertEqual(costs(), gives)
            self.forget()

    def test_a4_a_figure_that_is_written_as_text(self):
        """A TypeError stopped every whole job of that stack."""
        self.row()
        file, = self.locks.glob('measured/*.jsonl')
        row = json.loads(file.read_text())
        for new, gives in (({'private_gb': '29.84'}, 31.84), ({'minutes': '1.9'}, 31.84), ({'private_gb': ' 29.84', 'minutes': '1.9'}, 31.84), ({'private_gb': True}, 32.), ({'minutes': True}, 32.),
                           ({'private_gb': 'much'}, 32.), ({'private_gb': None}, 32.), ({'private_gb': [30]}, 32.), ({'private_gb': 'nan'}, 32.), ({'minutes': 'inf'}, 32.), ({'kind': 'fill'}, 32.)):
            file.write_text(json.dumps(row | new) + '\n')
            with self.subTest(new):
                self.assertEqual(self.costs(), [34., gives])
                self.assertIn('This stack took' if gives < 32 else 'where it was measured', whole.words(self.told(SPARING)))
        for program in (self.old, self.program):                                        # a program without the mark too, beside a good row
            its = {'kind': whole.kind_of('fill', program, FULL, (16,)), 'minutes': 2.}
            file.write_text(''.join(json.dumps(row | its | {'private_gb': gb}) + '\n' for gb in ('30.5', 30.8)))
            self.assertEqual(self.costs(program=program)[0], 32.8)

    def test_a4_a_nonsense_row_keeps_no_job_back(self):
        self.row(900., SPARING)
        self.row(900., FULL, stack=self.another())
        c = self.told()
        self.assertEqual([c.private, c.slower[0].private], [34., 32.])
        self.assertIn('2 rows of what jobs took say more than this PC has at all, and were passed over', whole.words(c))
        whole.learn(self.shots, whole.kind_of('fill', self.old, FULL, (16,)), {'private_gb': 900., 'minutes': 1.})
        self.assertEqual(self.costs(program=self.old), [34.])

    def test_a5_a_render_counts_for_a_fill_and_a_smaller_place_does_not(self):
        plain = ['--merge', 'pyramid', '--srgb']
        self.row(27., job='render', arguments=plain)
        self.assertEqual(self.costs()[1], 29.)
        self.assertEqual(self.costs(job='render', arguments=plain)[1], 29.)
        for p in self.locks.glob('measured/*'):
            p.unlink()
        self.row(27., arguments=(800,))
        self.assertEqual(self.costs(arguments=(800,))[1], 29.)
        self.assertEqual(self.costs(arguments=(1600,))[1], 32.)                         # a larger place
        self.assertEqual(self.costs(job='render', arguments=plain)[1], 29.)
        self.assertEqual(self.costs(job='render', arguments=[*plain, '--limit', '8'])[1], 32.)
        for p in self.locks.glob('measured/*'):
            p.unlink()
        self.row(12., job='render', arguments=[*plain, '--limit', '8'])
        self.assertEqual(self.costs()[1], 32.)
        self.row(20., ended='ended')                                                    # one that was ended only raises
        self.assertEqual(self.costs()[1], 32.)
        self.row(33., ended='ended')
        self.assertEqual(self.costs()[1], 33.)
        self.assertFalse(self.told().slower[0].proven)

    def test_a6_a_pace_that_nobody_listed(self):
        self.assertGreaterEqual(self.costs({'STREHL_DECODE_THREADS': '16', 'STREHL_READ_AHEAD_MB': '3072', 'STREHL_PYRAMID_WORKERS': '16'})[0], 45.)
        self.assertGreaterEqual(self.costs({'STREHL_DECODE_THREADS': 'auto', 'STREHL_READ_AHEAD_MB': '', 'STREHL_PYRAMID_WORKERS': ''})[0], 45.)
        for threads, ahead, workers, gb in ((3, 2048, 1, 34.), (4, 512, 1, 34.), (3, 512, 2, 34.), (2, 512, 1, 32.), (1, 1, 1, 32.), (5, 2048, 2, 35.), (4, 3072, 2, 35.)):
            self.assertEqual(self.costs({'STREHL_DECODE_THREADS': str(threads), 'STREHL_READ_AHEAD_MB': str(ahead), 'STREHL_PYRAMID_WORKERS': str(workers)})[0], gb)

    # ---- B. the step down ---------------------------------------------------------------------------------------

    def rules(self):
        """(the forecast of the new rule with a row of its own, main's)."""
        self.row()
        return self.told(), self.told(program=self.old)

    def test_b1_it_starts_sooner(self):
        """On a steady PC, with the floor of this one. A program without the cuts starts at 37 after half an hour, and at 49 at once."""
        new, main = self.rules()
        (self.locks / 'floor.txt').write_text('35\n')
        still = (0, 60)
        for room in (34.9, *(half / 2 for half in range(60, 101))):
            (self.locks / 'floor.txt').write_text('35')
            got = begins(new, room, still, 0)
            (self.locks / 'floor.txt').unlink()
            old = begins(main, room, still, 0)
            with self.subTest(room=room):
                self.assertEqual(got is not None, room >= 35)
                self.assertEqual(old is not None, room >= 37)
                if old:
                    self.assertLessEqual(got[0], old[0])
                if got:
                    self.assertEqual(got[0] < 60, room >= 47)
                    self.assertEqual(got[1], 'full' if room >= 49 else 'sparing')         # B6: also where main starts the full one after half an hour
        stranger = self.told(stack=self.another())                                      # a stack that nobody measured starts where main starts, at the sparing pace under 49
        for room in (35., 36.9, 37., 46.9, 48.9, 49.):
            with self.subTest('nobody measured this stack', room=room):
                got, old = begins(stranger, room, still, 0), begins(main, room, still, 0)
                self.assertEqual(got, old and (old[0], 'full' if room >= 49 else 'sparing'))
                self.assertEqual(got is not None, room >= 37)

    def tally(self, cost, rooms, rows=BURSTS, speeds=(0, FAST, SLOW), phases=None, guard=GUARD_S, peaks=None, once=False):
        """{(row, speed): [starts, ended by the guard, another program under 0]}, over all rooms, phases and true peaks. `once`: of those alone that start at once."""
        out = {}
        for name in rows:
            burst = BURSTS[name]
            for room in rooms:
                for phase in range(0, burst[1] or 1200, phases or 30):
                    if not (got := begins(cost, room, burst, phase)) or once and got[0] >= 60:
                        continue
                    for speed in speeds:
                        for peak in (peaks or TRUE)[got[1]]:
                            ended, under = plays(room, burst, speed, got[0], phase, peak, guard, 1.9 if got[1] == 'sparing' else 1.9 / 1.15)
                            its = out.setdefault((name, speed), [0, 0, 0])
                            for k, v in enumerate((1, ended, under)):
                                its[k] += v
        return out

    def test_b2_no_burst_that_was_seen_does_harm(self):
        """A coarse walk of the grid that whole-jobs-2/bursts.py walks in full. Who comes each 45 minutes is seen by no half hour, and starts after one are not counted here."""
        new, _ = self.rules()
        stranger = self.told(stack=self.another())
        (self.locks / 'floor.txt').write_text('35')
        for name, cost, rooms in (('measured', new, (35., 36.5, 37.5, 39., 41.5, 43., 45., 49.)), ('nobody measured it', stranger, (37., 41.5, 45., 49.))):
            got = self.tally(cost, (*rooms, 47., 51.), phases=90, rows=[n for n in BURSTS if n not in UNSEEN])
            # A start at once has seen nothing, and keeps room for a burst of 12 GB. So the rows that no half hour sees do no harm there.
            got |= self.tally(cost, (47., 48.5, 49., 51.), phases=90, rows=UNSEEN, once=True)
            self.assertEqual({k: v for k, v in got.items() if v[1] or v[2]}, {}, name)
            self.assertGreater(sum(v[0] for v in got.values()), 100)
            self.assertGreater(sum(v[0] for (n, _), v in got.items() if BURSTS[n][0] > 8), 10)

    def test_b2_a_burst_of_over_8_gb_counts_at_each_pace(self):
        """49 GB for a start at once hold 34, 3 and a burst of 12. One that was seen and was larger asks for more, as on main."""
        new, main = self.rules()
        for name, cost, starts in (('the bench chooses', new, ((34.84, SPARING), (37., FULL))), ('main', main, ((37., FULL),)), ('full, named', self.told(FULL), ((37., FULL),)),
                                   ('sparing, named', self.told(SPARING), ((34.84, SPARING),))):
            for gb in (12.5, 14., 20.):
                pace._forget()
                s = pace.Steady(cost)
                for left in (60., 60., 60. - gb, 60. - gb, 60., 60.):
                    with mock.patch.object(pace, 'room', lambda: (left, 200.)):
                        s.look()
                for (least, is_), under in zip(starts, (None, *(p for _, p in starts))):
                    for more, gives in ((-.05, under), (.05, is_)):
                        with self.subTest(name, gb=gb, room=least + gb + more), mock.patch.object(pace, 'room', lambda: (least + gb + more, 200.)):
                            self.assertEqual(None if s.short() else {k: s.cost.pace[k] for k in FULL}, gives)
        # The same as it plays: the burst is there at the first look, and comes again while the job runs.
        rooms, burst = (45., 46., 48., 49., 50., 51., 55.), (14, 120)
        got = [(room, begins(new, room, burst, phase), phase) for room in rooms for phase in (0, 30)]
        self.assertTrue(any(at for _, at, _ in got))
        for room, at, phase in got:
            for speed in (0, FAST, SLOW):
                for peak in TRUE[at[1]] if at else ():
                    with self.subTest(room=room, phase=phase, speed=speed, peak=peak):
                        self.assertEqual(plays(room, burst, speed, at[0], phase, peak, minutes=1.9 if at[1] == 'sparing' else 1.9 / 1.15), (False, False))
        self.row(**bench.RENDER)
        said, got, _ = self.on_a_clock(self.window, 1700, lambda t: 47. - 14 * (t < 60))
        self.assertEqual((got, self.stacks()), (None, []), said)                        # 14 and 34.8, or 37 at full pace
        said, got, _ = self.on_a_clock(self.window, 1700, lambda t: 50. - 14 * (t < 60))
        self.assertIn('this PC can promise 50 GB more, and at full pace it starts with 51. So it works at a sparing pace', ' '.join(said.split()))

    def test_b8_a_late_guard_leaves_somebody_under_zero(self):
        """Where nobody could see the burst, the guard is what protects, if it comes slowly enough. It is asked at rooms where the job starts after looking on."""
        new, _ = self.rules()
        args = dict(rooms=(35., 36.), rows=UNSEEN[:1], phases=30, speeds=(SLOW,))
        self.assertEqual(self.tally(new, **args)[UNSEEN[0], SLOW][2], 0)
        self.assertGreater(self.tally(new, guard=GUARD_S + 5, **args)[UNSEEN[0], SLOW][2], 0)

    def heavy(self, works):
        """A program of the keeper's list on the planted clock. `works(t)`: does it compute then."""
        spent = [0., None]

        def look():
            now = pace.time.monotonic()
            spent[1] = spent[1] or now
            spent[0] += (now - spent[1]) * works(now)
            spent[1] = now
            return [types.SimpleNamespace(pid=7, name=lambda: 'planted-work.exe', create_time=lambda: 1., cpu_times=lambda: (spent[0], 0.),
                                          memory_info=lambda: types.SimpleNamespace(private=2 ** 30, rss=0))]
        return mock.patch.object(pace.psutil, 'process_iter', look)

    def test_b5_no_start_beside_the_other_heavy_work(self):
        (self.locks / 'beside.txt').write_text('planted-work.exe\n')
        for room in (37., 45., 60.):
            with self.subTest(room=room), self.heavy(lambda t: True):
                said, got, _ = self.on_a_clock(self.window, 3600, lambda t: room)
                self.assertEqual((got, self.stacks()), (None, []))
                self.assertNotIn('planted-work', said)
        self.assertIn("this PC's other heavy work has worked within 10 minutes", ' '.join(said.split()))
        with self.heavy(lambda t: False):
            said, got, signs = self.on_a_clock(self.window, 3600, lambda t: 60.)
        self.assertIsNotNone(got, said)
        self.assertGreater(len(signs), 590)

    def test_b5_what_comes_after_the_start_ends_the_job(self):
        """The room falls while the engine runs, by 4 GB and by 8, a second after the start and later: the job is ended, and not the others."""
        for after, takes in ((0, 34.), (2, 34.), (2, 38.)):
            for p in self.engine.glob('running-*'):
                p.unlink()
            (self.engine / 'slow').write_text('60')
            with self.subTest(after=after, takes=takes):
                began = []

                def room():
                    if list(self.engine.glob('running-stack-*')) and not began:
                        began.append(time.time())
                    return (36.9 - takes if began and time.time() - began[0] >= after else 60.), 200.
                with mock.patch.object(pace, 'room', room), self.assertRaisesRegex(RuntimeError, 'this PC could promise less than 3 GB'):
                    self.wait_for(self.window)
                self.assertEqual([p.name for p in self.engine.glob('running-*') if self.lives(p)], [])

    def test_b6_b7_the_pace_that_is_taken_is_handed_on_and_said(self):
        for x, (room, is_) in enumerate(((60., FULL), (49., FULL), (48.5, SPARING), (37., SPARING))):
            self.forget()
            with self.subTest(room=room):
                said, got, signs = self.on_a_clock(lambda: self.window(8 + 16 * x), 4000, lambda t: room)
                self.assertIsNotNone(got, said)
                self.assertEqual({k: v for k, v in self.seen()[-1][1].items() if k in FULL}, is_)
                self.assertEqual([row['kind']['how'][1:] for row in whole._rows('*.jsonl')], [[*is_.values()]])      # and written down under it
                said = ' '.join(said.split())
                self.assertEqual(said.count('sparing pace,'), is_ == SPARING, said)
                self.assertEqual('No pixel changes' in said, is_ == SPARING)
                self.assertEqual(len(signs) > 1700, is_ == SPARING)
        self.assertRegex(said, r'this PC can promise 37 GB more, and at full pace it starts with 49\. So it works at a sparing pace, 3 decoder threads, 512 MB read ahead, 1 worker, '
                         r'and is expected to take \d+\. No pixel changes\. It takes about 0\.\d( to 0\.\d)? minutes longer, by what one other stack showed')
        self.forget()
        said = self.on_a_clock(lambda: self.window(200), 4000, lambda t: 37.)[0]
        self.assertIn('Nobody has measured this program at this pace yet', said)

    def renders(self):
        """The made-up engine makes a picture and a master too."""
        (self.engine / 'engine.py').write_text((self.engine / 'engine.py').read_text().replace("elif words[0] == 'stack':", "elif words[0] == 'stack' and '--keep-window' not in words:\n"
                                               "    for w in ('--out', '--linear-master'):\n        pathlib.Path(of(w)).write_bytes(b'light' * 9)\nelif words[0] == 'stack':", 1))

    def test_b6_a_render_too(self):
        self.renders()
        got, hows = {}, set()
        for room in (49., 37.):
            self.forget()
            said, r, _ = self.on_a_clock(lambda: render.fold(self.shots, program=self.program, out=self.root / f'r{room:.0f}'), 4000, lambda t: room)
            self.assertEqual((r['exit'], r['stopped']), (0, ''), said)
            got[room] = r, self.seen()[-1][1]
            hows |= {tuple(row['kind']['how']) for row in whole._rows('*.jsonl')}
        self.assertEqual([{k: v for k, v in got[room][1].items() if k in FULL} for room in (49., 37.)], [FULL, SPARING])
        self.assertEqual(got[49.][0]['key'], got[37.][0]['key'])                          # the same name: no pixel depends on it
        self.assertEqual(hows, {('auto', *FULL.values()), ('auto', *SPARING.values())})      # and each is written down under its own pace

    def test_what_a_person_names(self):
        for value, gives in (('45', FULL), ('37', FULL), ('36.9', SPARING), ('35', SPARING), ('34.9', None), ('34.9 anyway', SPARING), ('37 anyway', FULL)):
            with self.subTest(value), mock.patch.dict(os.environ, BENCH_ROOM_GB=value):
                s = pace.Steady(self.told())
                gb = float(value.split()[0])
                with mock.patch.object(pace, 'room', lambda: (gb, 200.)):
                    self.assertEqual(s.short(), '')                                     # at once
                self.assertEqual((None if s.cost.under and not s.cost.dares else {k: s.cost.pace[k] for k in FULL}), gives)
                if gives is None:
                    self.assertIn("BENCH_ROOM_GB='34.9 anyway'", s.cost.second)
        for value, under in (('36', True), ('37', False)):                              # for a program without the mark too
            with mock.patch.dict(os.environ, BENCH_ROOM_GB=value):
                self.assertEqual(bool(self.told(program=self.old).under), under)
        with mock.patch.dict(os.environ, BENCH_SPARE_GB='5'), mock.patch.object(pace, 'room', lambda: (38., 200.)):
            s = pace.Steady(self.told())
            self.assertEqual((s.short(), s.cost.pace), ('', SPARING))

    def test_the_floor_only_raises(self):
        file = self.locks / 'floor.txt'
        ask = lambda: (lambda new: [round(pace.Steady(new)._asks(c)[0], 2) for c in (new, *new.slower)])(self.told())
        without = ask()
        for text in ('1', '34.9', '\ufeff35', '35.0\n'):
            file.write_text(text, 'utf-8')
            self.assertEqual(ask(), without, text)
        file.write_text('50')
        self.assertEqual(ask(), [50., 50.])
        for value in ('45', '45 anyway'):                                               # nor does a named figure go under it
            with mock.patch.dict(os.environ, BENCH_ROOM_GB=value), mock.patch.object(pace, 'room', lambda: (49., 200.)):
                self.assertRegex(pace.Steady(self.told()).short(), 'programs, 50 are needed, for the keeper of this PC lets no whole job start with less$')
        for text, says in (('50', '49 GB can still be promised to programs, 50 are needed, for the keeper of this PC lets no whole job start with less'),
                           ('45.5', ''), ('40', '30 GB can still be promised to programs, 49 are needed now, or 40 when it has looked on for 30 minutes'),
                           ('30', '30 GB can still be promised to programs, 49 are needed now, or 37 when it has looked on for 30 minutes')):
            file.write_text(text)
            pace._forget()
            with self.subTest(floor=text), mock.patch.object(pace, 'room', lambda: (49. if float(text) > 45 else 30., 200.)):
                self.assertEqual(pace.Steady(self.told()).short(), says)
        self.row()
        file.write_text('35')
        with mock.patch.object(pace, 'room', lambda: (34.9, 200.)):
            self.assertIsNone(begins(self.told(), 34.9, (0, 60), 0))
            self.assertIsNotNone(begins(self.told(), 35., (0, 60), 0))

    def test_a_burst_that_nobody_saw(self):
        """What a start at once keeps for others: 3 GB, and the largest burst that this PC has shown, 11.8 GB, rounded up. The keeper may name another."""
        file, figures = self.locks / 'burst.txt', lambda: [round(c.room, 2) for c in (self.told(), *self.told().slower, self.told(program=self.old))]
        self.assertGreaterEqual(whole.BURST, max(gb for gb, _ in BURSTS.values()))
        self.assertEqual(figures(), [34 + 3 + whole.BURST] * 3)
        self.row()
        for text, gb in ((None, 12.), ('8', 8.), ('\ufeff20\r\n', 20.), ('12', 12.)):
            if text:
                file.write_text(text, 'utf-8')
            with self.subTest(text):
                self.assertEqual(figures(), [34 + 3 + gb, round(31.84 + 3 + gb, 2), 34 + 3 + gb])
                self.assertEqual([round(c.least, 2) for c in (self.told(), *self.told().slower)], [37., 34.84])      # who looked on has seen what comes
                self.assertEqual(f'keep room for a burst of {gb:g} GB' in '\n'.join(pace.standing(self.locks)), gb != 12)
        with mock.patch.dict(os.environ, BENCH_ROOM_GB='38'):
            self.assertEqual(self.told().room, 38.)

    def test_a_file_of_the_keeper_that_is_broken_refuses(self):
        floor, beside, burst = (self.locks / f'{n}.txt' for n in ('floor', 'beside', 'burst'))
        wrong = [(floor, t) for t in ('', ' \n', 'nan', 'inf', '-1', '0', '35,0', '35 36', '35\n36', '900', 'none')] + [(burst, t) for t in ('', 'nan', '-1', '12,5', '900', 'x')] + [
            (beside, t) for t in ('', '\n \n', 'a/b', 'C:\\x\\y.exe', 'python', 'Python3.exe\nx', 'strehl.exe', 'x\nstrehl-main', '.exe')]
        for n, (file, text) in enumerate(wrong):
            file.write_text(text)
            with self.subTest(file=file.name, text=text), self.assertRaisesRegex(ValueError, file.name):
                self.wait_for(self.window)
            if n < 3:
                with contextlib.redirect_stdout(io.StringIO()), self.assertRaisesRegex(render.Refused, file.name):
                    render.fold(self.shots, program=self.program)
            file.unlink()
        for file in (floor, beside, burst):
            file.mkdir()
            with self.assertRaisesRegex(ValueError, file.name):
                self.told()
            file.rmdir()
            # A link, with words that would be good in a file. Windows lets not everybody make one, so it is played: the file is there, and says that it is a link.
            file.write_text('planted-work' if file == beside else '35')
            self.told()
            is_link = Path.is_symlink
            with mock.patch.object(Path, 'is_symlink', lambda p: p.name == file.name or is_link(p)), self.assertRaisesRegex(ValueError, file.name):
                self.told()
            file.unlink()
        self.assertEqual((self.stacks(), self.left()), ([], ['queue', 'slots.txt']))
        for data in ('35\r\n'.encode('utf-8-sig'), '35'.encode('utf-16')):
            floor.write_bytes(data)
            self.assertEqual(whole.floor(), 35.)

    def test_a_file_that_breaks_while_a_job_waits(self):
        """It goes on waiting and says so, and starts when the file is well again. And both are read at the last look."""
        floor = self.locks / 'floor.txt'

        def room(t):
            if 100 < t < 2500:
                floor.write_text('none')
            elif t >= 2500 and floor.exists():
                floor.unlink()
            return 37.
        said, got, signs = self.on_a_clock(self.window, 4000, room)
        self.assertIsNotNone(got, said)
        self.assertGreater(len(signs), 2400)
        self.assertEqual(said.count('It waits: floor.txt'), 1, said)
        for file, text in ((floor, '60'), (self.locks / 'beside.txt', 'planted-work')):
            took = pace._all_locks

            def last(*given, file=file, text=text):
                file.write_text(text)                                                   # after every look but the last
                return took(*given)
            before = len(self.stacks())
            with self.subTest(file.name), mock.patch.object(pace, '_all_locks', last):
                said, got, _ = self.on_a_clock(lambda: self.window(40), 300, lambda t: 49.)
                self.assertEqual((got, len(self.stacks())), (None, before), said)
            file.unlink()

    def test_the_list_that_a_lane_names_adds_to_the_keepers(self):
        (self.locks / 'beside.txt').write_text('One.exe\n\ntwo\n')
        more = self.root / 'more.txt'
        more.write_text('three\ntwo.exe')
        self.assertEqual(whole.beside(), ('one', 'two'))
        with mock.patch.dict(os.environ, FILL_BESIDE=str(more)):
            self.assertEqual(whole.beside(), ('one', 'three', 'two'))
            more.write_text('')
            with self.assertRaisesRegex(ValueError, 'FILL_BESIDE'):
                self.told()
            more.unlink()
            with self.assertRaisesRegex(ValueError, 'FILL_BESIDE'):
                self.told()

    def test_the_queue_says_what_the_keeper_wrote(self):
        self.assertNotIn('floor', '\n'.join(pace.standing(self.locks)))
        (self.locks / 'floor.txt').write_text('35')
        (self.locks / 'beside.txt').write_text('planted-work\nanother-one')
        for works, busy in ((True, 1), (False, 0)):
            with self.heavy(lambda t: works):
                said = '\n'.join(pace.standing(self.locks))
            self.assertIn('the floor is 35 GB', said)
            self.assertIn(f'has 2 names, {busy} at work now', said)
            self.assertNotIn('planted', said)
        (self.locks / 'floor.txt').write_text('much')
        self.assertIn('No whole job starts: floor.txt', '\n'.join(pace.standing(self.locks)))

    # ---- C and D. what changes no pixel, and a caller's own pace ------------------------------------------------

    def test_c4_who_has_room_gets_what_main_gave(self):
        """The command, the switches and the store's note as main made them, written out here."""
        for x, room in enumerate((49., 50., 60., 200.)):
            with mock.patch.object(pace, 'room', lambda: (room, 200.)):
                w = self.wait_for(lambda: self.window(8 + 16 * x))[1]
            words, switches = self.seen()[-1]
            work = Path(words[words.index('--out') + 1]).parent
            self.assertEqual(words, ['stack', str(self.shots), '--merge', 'pyramid', '--srgb', '--out', str(work / 'photo.tiff'), '--linear-master', str(work / 'master.tiff'),
                                     '--keep-window', f'{16 * x},0,16,16,0', '--window-store', str(self.store)])
            self.assertEqual(switches, bench.RENDER | FULL | {'STREHL_CACHE_DIR': str(work / 'cache')})
            files = [(p.name, p.stat().st_size, p.stat().st_mtime_ns) for p in sorted(self.shots.iterdir()) if p.is_file()]
            asked = json.dumps([whole.closed.sha(self.program), str(self.shots), files, [16 * x, 0, 16, 16], 0, bench.RENDER, None])
            self.assertEqual(w._note.name, bench._sha(asked.encode())[:24] + '.json')
        self.assertEqual(bench.PACE, FULL)

    def test_d1_a_callers_own_pace_stands(self):
        for x, (named, room, is_) in enumerate((({'STREHL_DECODE_THREADS': '8'}, 200., FULL | {'STREHL_DECODE_THREADS': '8'}),
                                                ({'STREHL_DECODE_THREADS': '3'}, 37., SPARING), ({'STREHL_PYRAMID_WORKERS': '1'}, 37., SPARING), (SPARING, 200., SPARING))):
            said, got, _ = self.on_a_clock(lambda: self.window(8 + 16 * x, switches=named), 4000, lambda t: room)
            self.assertIsNotNone(got, said)
            self.assertEqual({k: v for k, v in self.seen()[-1][1].items() if k in FULL}, is_)
        said, got, _ = self.on_a_clock(lambda: self.window(200, switches=FULL), 4000, lambda t: 36.)
        self.assertIsNone(got)
        with mock.patch.dict(bench.PACE, SPARING):                                       # as lanes did it until now
            self.assertIsNotNone(self.on_a_clock(lambda: self.window(240), 4000, lambda t: 200.)[1])
        self.assertEqual({k: v for k, v in self.seen()[-1][1].items() if k in FULL}, SPARING)

    def test_d2_a_pace_makes_no_other_window(self):
        a = self.wait_for(lambda: self.window(switches=SPARING))[1]
        b = self.wait_for(self.window)[1]
        self.assertEqual((a._note, len(self.stacks())), (b._note, 1))
        self.wait_for(lambda: self.window(switches={'STREHL_GPU_FOLD': 'off'}))
        self.assertEqual(len(self.stacks()), 2)

    def test_d2_nor_another_render(self):
        program, starts = self.maker()
        keys = []
        for switches in ({}, SPARING, {'STREHL_GPU_FOLD': 'off'}):
            r = self.wait_for(lambda: render.fold(self.shots, program=program, switches=switches))[1]
            keys.append(r['key'])
        self.assertEqual((keys[0] == keys[1], keys[0] == keys[2], starts()), (True, False, 2))

    def test_d3_a_command_without_a_pace_gets_the_benchs(self):
        for name, (env, room, is_) in {'one': ({}, 200., FULL), 'two': ({'STREHL_DECODE_THREADS': '16'}, 200., FULL | {'STREHL_DECODE_THREADS': '16'}), 'three': ({}, 37., SPARING)}.items():
            self.forget()
            words = [self.program, 'stack', self.shots, '--keep-window', '0,0,16,16,0', '--window-store', self.store]
            said, got, _ = self.on_a_clock(lambda: render.run(name, 1, words, env=env), 4000, lambda t: room)
            self.assertEqual(got['exit'], 0, said)
            self.assertEqual({k: v for k, v in self.seen()[-1][1].items() if k in FULL}, is_)

    def test_a_job_inside_another_takes_its_pace(self):
        def both():
            with render.whole('two things', self.shots, program=self.program, arguments=['--merge', 'pyramid', '--srgb']) as cost:
                self.window()
                with render.whole('a part of it', self.shots) as inner:
                    self.window(40, switches={'STREHL_DECODE_THREADS': '8'})                 # and a pace that is named stands there too
                    return cost.pace, inner.pace
        said, got, _ = self.on_a_clock(both, 4000, lambda t: 37.)
        self.assertEqual(got, (SPARING, SPARING), said)
        self.assertEqual([{k: v for k, v in its.items() if k in FULL} for _, its in self.seen()[-2:]], [SPARING, SPARING | {'STREHL_DECODE_THREADS': '8'}])
        self.assertIsNone(pace.chosen())

    # ---- E. what it took ----------------------------------------------------------------------------------------

    def test_e1_what_a_job_took_is_known_to_all(self):
        mine = self.root / 'mine'
        with mock.patch.dict(os.environ, BENCH_MEASURED=str(mine)):
            self.assertIsNotNone(self.wait_for(self.window)[1])
            here, there = ([*d.glob('*.jsonl')] for d in (mine, self.locks / 'measured'))
            self.assertEqual(([p.name for p in here], here[0].read_bytes()), ([p.name for p in there], there[0].read_bytes()))
            self.assertEqual(len(whole._rows('*.jsonl')), 1)
        self.assertEqual(len(self.told(bench.RENDER | FULL).runs), 1)                                  # another lane, with the lock folder alone
        text = there[0].read_text()
        row = json.loads(text)
        self.assertEqual((row['short'], row['keeper']), (None, 'floor 0 list 0'))
        for word in (self.shots.name, self.root.name, self.program.stem, 'planted'):
            self.assertNotIn(word, text + there[0].name)
        with open(there[0], 'a') as f:
            f.write(text[:40])
        self.assertEqual(len(self.told(bench.RENDER | FULL).runs), 1)

    def test_e1_one_folder_that_cannot_be_written_loses_its_own_row(self):
        mine = self.root / 'mine'
        for x, (bad, good, word) in enumerate(((mine, self.locks / 'measured', 'the folder of the lane'), (self.locks / 'measured', mine, 'the lock folder'))):
            for d in (mine, self.locks / 'measured'):
                shutil.rmtree(d, ignore_errors=True)
            bad.write_text('no folder')
            with self.subTest(word), mock.patch.dict(os.environ, BENCH_MEASURED=str(mine)):
                said, got = self.wait_for(lambda: self.window(8 + 16 * x))
                self.assertIsNotNone(got, said)
                self.assertEqual(said.count(f'What it took could not be written down in {word}'), 1, said)
                self.assertEqual(len([*good.glob('*.jsonl')]), 1)
            bad.unlink()

    def test_e1_each_folder_is_asked_just_before_it_is_written(self):
        one, seen = self.rig()
        before, kind = seen(), whole.kind_of('fill', self.program, FULL, (16,))
        for bad, good in (('BENCH_MEASURED', 'BENCH_LOCKS'), ('BENCH_LOCKS', 'BENCH_MEASURED')):
            fine = self.root / f'fine-{bad}'
            with self.subTest(bad), mock.patch.dict(os.environ, {bad: str(one / 'new'), good: str(fine)}):
                self.assertIn('could not be written down', whole.learn(self.shots, kind, {'private_gb': 3., 'minutes': 1.}))
            self.assertEqual((seen(), len([*fine.rglob('*.jsonl')])), (before, 1))

    def test_e1_each_row_says_the_pace_at_which_its_job_ran(self):
        """A run at the sparing pace that is written down as a full one sends the stack to the full pace the next time, with too low a forecast."""
        self.renders()
        command = [self.program, 'stack', self.shots, '--keep-window', '0,0,16,16,0', '--window-store', self.store]
        for door, call in {'a fill': lambda n: self.window(8 + 16 * n), 'a render': lambda n: render.fold(self.shots, program=self.program, out=self.root / f'e{n}'),
                           'a command': lambda n: render.run(f'e{n}', 1, command)}.items():
            self.forget()
            rows = []
            # From the second on the stack is measured at the sparing pace. So it starts with 36, and with 41 at once, where the full pace would not.
            for n, (room, is_) in enumerate(((37., SPARING), (38., SPARING), (36., SPARING), (41., SPARING), (49., FULL))):
                with self.subTest(door, room=room):
                    said, got, _ = self.on_a_clock(lambda: call(n), 4000, lambda t: room)
                    self.assertIsNotNone(got, said)
                    rows.append([*is_.values()])
                    self.assertEqual({k: v for k, v in self.seen()[-1][1].items() if k in FULL}, is_)
                    self.assertEqual([row['kind']['how'][1:] for row in whole._rows('*.jsonl')], rows)

    # ---- F. one call --------------------------------------------------------------------------------------------

    def quiet_pc(self, at=(400, 400)):
        """An older window of a stack with a record of its groups, a list, and a look that takes no half minute. Gives the words of a lane's call."""
        import hashlib
        engine = self.engine / 'engine.py'
        engine.write_text(engine.read_text('utf-8').replace("'switches': {}}", "'stack': [['%d' % k, 0] for k in range(2)], 'map_sha256': sha(b'a map'), 'switches': {}}"), 'utf-8')
        engine.write_text(engine.read_text('utf-8').replace("print('kept window", "(kept / 'map.txt').write_bytes(b'a map')\n    if (here / 'twice').exists():\n        (store / 'second').mkdir(exist_ok=True)\n        (store / 'second/window.json').write_text('{}')\n    if (here / 'says').exists():\n        print((here / 'says').read_text(), "
                                                            "flush=True)\n        time.sleep(60)\n    print('kept window", 1), 'utf-8')
        self.stack = self.root / 'k7' / 'mai'                                          # two short names that stand nowhere else
        shutil.copytree(self.shots, self.stack)
        older = self.wait_for(lambda: bench.window(self.stack, at=at, size=16, turn=0))[1].folder
        record = self.root / 'render'
        record.mkdir()
        self.groups = record / 'result.four-shot-groups.json'
        self.groups.write_text(json.dumps({'capture': str(self.stack), 'groups': [{'member1': str(self.stack / f'made-{k}.ARW')} for k in range(2)]}))
        (self.locks / 'beside.txt').write_text('planted-work\n')
        for name in ('IDLE_LOOK_S', 'IDLE_S'):
            p = mock.patch.object(pace, name, .1)
            p.start()
            self.addCleanup(p.stop)
        p = mock.patch.object(whole, 'window_gb', lambda size, planes: .001)
        p.start()
        self.addCleanup(p.stop)
        self.forget()                                                                  # what the made-up engine took for the older window
        for p in (*self.engine.glob('seen-*'), *self.engine.glob('stack-*')):
            p.unlink()
        return dict(program=self.program, sha256=hashlib.sha256(self.program.read_bytes()).hexdigest()[:12], like=older, record=record, turn=0)

    def lane(self, **more):
        """(what the call said, what it gave, what it refused with)."""
        out, got, why = io.StringIO(), None, ''
        pace._forget()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            try:
                got = fills.fill('one', self.root / 'lane', **{'hours': 90 / 3600} | self.call | more)
            except (fills.Refused, fills.Failed) as told:
                why = f'{type(told).__name__}: {told}'
        for name in ('mai', 'k7', 'planted'):
            self.assertNotRegex(out.getvalue() + why, rf'(?<![a-z0-9]){name}(?![a-z0-9])')
        return out.getvalue(), got, why

    def test_f_a_lanes_whole_script(self):
        self.call = self.quiet_pc()
        opened, was = [], dict(os.environ)
        W._planted[0] = lambda event, given: opened.append(str(given[0])) if event == 'open' and given and isinstance(given[0], (str, os.PathLike)) else None
        try:
            for go in ((), [], ''):
                said, got, why = self.lane(go=go)
                self.assertEqual((got, why), (None, ''), said)
                self.assertIn('Nothing was started. With --go it fills', said)
            for go in ('go', ['--goo'], ['--go', 'x'], ['--dry']):
                said, got, why = self.lane(go=go)
                self.assertIn('--go is the one word that starts a fill. Nothing was started', why)
        finally:
            W._planted[0] = None
        self.assertTrue(opened)
        self.assertLessEqual({Path(p).name for p in opened if str(self.stack).lower() in p.lower()}, {'events.jsonl', 'window.json'})      # no shot
        self.assertEqual((self.stacks(), (self.root / 'lane').exists(), self.left()), ([], False, ['beside.txt', 'queue', 'slots.txt']))
        said, got, why = self.lane(go=['--go'])
        self.assertEqual(why, '', said)
        self.assertEqual((len(self.stacks()), got.folder.parent, dict(os.environ) == was), (1, self.root / 'lane/store-one', True))
        for line in ('the look: 200.0 GB of room, and 37 are the least', 'the forecast: ', f'the fill runs in process {os.getpid()}', 'the shots: those of the older window',
                     'the place: that of the older window', 'the next forecast: ', '"private_gb"'):
            self.assertIn(line, said)
        # The made-up engine calls itself `b`, and so it is told.
        self.assertIn('the program: NOT THE ONE THAT WAS ASKED', said)
        self.assertEqual(len([*(self.locks / 'measured').glob('*.jsonl')]), 1)
        words, switches = self.seen()[-1]
        self.assertEqual(Path(switches['STREHL_WARPMAP']).name, 'map.txt')
        said, got, why = self.lane(go=['--go'])
        self.assertIn('store-one is there already: it is filled once, and never twice', why)
        self.assertEqual(len(self.stacks()), 1)

    def test_f_the_look_is_of_the_stack_that_would_be_filled(self):
        """The older window says that no plane had a shorter exposure, and the journal beside the shots that one has. And what this stack took counts."""
        self.call = self.quiet_pc()
        note = self.call['like'] / 'fill.json'
        note.write_text(json.dumps(json.loads(note.read_text('utf-8')) | {'short': False}))
        (self.stack / 'events.jsonl').write_text(''.join(json.dumps({'event': 'plane', 'data': {'tier': t, 'response': {'files': [{'plane': k}]}}}) + '\n'
                                                         for k, t in enumerate(('base', 'highlight', 'base'))))
        for gb, least in ((None, 37), (29.84, 35)):
            if gb:
                self.row(gb, stack=self.stack, arguments=(16,), **bench.RENDER)
            with self.subTest(took=gb):
                said, got, why = self.lane()
                self.assertEqual((got, why), (None, ''), said)
                self.assertIn(f'the look: 200.0 GB of room, and {least} are the least', said)
                self.assertIn('the forecast: 3 planes, some with a shorter exposure too', said)

    def test_f_exactly_one_new_window(self):
        self.call = self.quiet_pc()
        (self.engine / 'twice').write_text('')
        said, got, why = self.lane(go=['--go'])
        self.assertRegex(why, '^Failed: 2 new windows lie in store-one, and the one that was asked for was to be there', said)
        self.assertNotIn('Nothing was started', why)
        (self.engine / 'twice').unlink()
        said, got, why = self.lane(go=['--go'], new=False)                              # what lay there before is not counted
        self.assertEqual((why, len(self.stacks())), ('', 1), said)

    def test_f2_each_reason_not_to_start(self):
        self.call = self.quiet_pc()
        one, seen = self.rig()
        at_rest, flag = self.heavy(lambda t: False), self.flag
        cases = {
            'the flag of a whole job': (lambda: flag.write_text('a job of the bench'), {}, 'the quiet flag stands'),
            'a flag that a person raised': (lambda: flag.write_text('the keeper: a game'), {}, 'the quiet flag stands'),
            'no lock folder': (lambda: os.environ.pop('BENCH_LOCKS'), {}, 'BENCH_LOCKS names no lock folder'),
            'no list': (lambda: (self.locks / 'beside.txt').unlink(), {}, "nobody wrote down what this PC's other heavy work is"),
            'another whole job': (lambda: ((self.locks / 'whole').mkdir(exist_ok=True), pace.take(self.locks / 'whole', 'another', 'a render', '{"room": 1, "free": 1, "private": 1, "minutes": ""}\n')), {}, 'another whole job is on this PC'),
            'another program': (lambda: None, {'sha256': 'ab' * 8}, 'the program is another one than the hash says'),
            'a hash too short to tell': (lambda: None, {'sha256': self.call['sha256'][:8]}, 'twelve letters at the least'),
            'no program': (lambda: None, {'program': self.root / 'none.exe'}, 'there is no such program'),
            'no shots': (lambda: None, {'record': None, 'stack': self.root / 'nowhere'}, 'the shots, or the placement, are not there'),
            'the store is there': (lambda: (self.root / 'lane/store-one').mkdir(parents=True), {}, 'store-one is there already'),
            'the store among shots': (lambda: None, {'store': one / 'new'}, 'BENCH_|capture folder|among'),
            'the folder among shots': (lambda: None, {'store': one.parent}, 'capture folder'),
            'a placement that is another': (lambda: (self.call['like'] / 'map.txt').write_text('another map'), {}, 'not the one that it was filled with'),
            'another count of groups': (lambda: self.groups.write_text(json.dumps(json.loads(self.groups.read_text()) | {'groups': json.loads(self.groups.read_text())['groups'][:1]})), {}, '1 groups of shots in the record, and 2'),
            'groups of two folders': (lambda: self.groups.write_text(self.groups.read_text().replace('made-1.ARW', '../made-1.ARW').replace(str(self.stack).replace('\\', '\\\\'), str(self.stack).replace('\\', '\\\\'), 1)), {}, 'more than one folder'),
            'another place': (lambda: None, {'at': (300, 300), 'size': 16}, 'of another place'),
            'a figure left over': (lambda: os.environ.update(BENCH_ROOM_GB='60'), {}, 'BENCH_ROOM_GB: take that away first'),
            'another left over': (lambda: os.environ.update(BENCH_SPARE_GB='1'), {}, 'BENCH_SPARE_GB: take that away first'),
            'a forecast over the figure': (lambda: None, {'room_gb': 34}, 'BENCH_ROOM_GB says 34 GB, and this job is expected to take 32'),
            'a switch that nobody knows': (lambda: None, {'switches': {'STREHL_NO_SUCH': '1'}}, 'STREHL_NO_SUCH is no switch'),
            'a floor that is broken': (lambda: (self.locks / 'floor.txt').write_text('much'), {}, 'floor.txt'),
        }
        keep = {p: p.read_bytes() for p in (self.groups, self.call['like'] / 'map.txt', self.locks / 'beside.txt')}
        before = seen()
        with at_rest:
            for name, (do, more, words) in cases.items():
                with self.subTest(name), mock.patch.dict(os.environ):
                    do()
                    said, got, why = self.lane(go=['--go'], **more)
                    self.assertRegex(why, '^Refused: .*' + words, said)
                    self.assertIn('Nothing was started', why)
                flag.unlink(missing_ok=True)
                (self.locks / 'floor.txt').unlink(missing_ok=True)
                for t in (self.locks / 'whole').glob('*'):
                    t.unlink()
                shutil.rmtree(self.root / 'lane', ignore_errors=True)
                for p, data in keep.items():
                    p.write_bytes(data)
            for where in (one / 'new', one, one.parent):                                    # already when it only looks
                self.assertRegex(self.lane(store=where)[2], '^Refused: .*capture folder')
            for go in ([], ['--go']):
                with self.assertRaisesRegex(fills.Refused, 'nothing is laid beside them'):
                    self.wait_for(lambda: fills.fill('one', one.parent, **self.call, go=go))
            with mock.patch.object(pace, 'room', lambda: (36.9, 200.)):
                self.assertRegex(self.lane(go=['--go'])[2], '36.9 GB of room, and 37 are asked')
            with mock.patch.object(whole, 'window_gb', lambda size, planes: 1e6):
                self.assertRegex(self.lane(go=['--go'])[2], 'GB of disk, and 1000003 are asked')
        with mock.patch.object(pace, 'at_work', lambda *a: (15, 2)):
            self.assertRegex(self.lane(go=['--go'])[2], "this PC's other heavy work is at work, 2 of 15 names")
        self.assertEqual((self.stacks(), self.seen(), seen()), ([], [], before))
        self.assertEqual((self.root / 'lane').exists(), False)

    def test_f2_what_ends_a_fill_that_runs(self):
        self.call = self.quiet_pc()
        (self.engine / 'says').write_text('blue lies +0.98 px off')
        heard = lambda said: f'blue lies wrong, in {self.stack}' if 'blue lies +0.98' in said else ''
        with mock.patch.dict(os.environ, STREHL_OF_THE_SHELL='1'):
            was = dict(os.environ)
            said, got, why = self.lane(go=['--go'], heed=heard)
            self.assertEqual({k: (was.get(k), os.environ.get(k)) for k in was.keys() | os.environ.keys() if was.get(k) != os.environ.get(k)}, {})      # as it was, also after a failure
        self.assertRegex(why, '^Failed: .*the fill was ended: blue lies wrong, in <the shots of one>')
        self.assertNotIn('Nothing was started', why)
        stop = self.root / 'stop-it'
        with mock.patch.object(pace.time, 'sleep', lambda s, sleep=time.sleep: (stop.write_text(''), sleep(min(s, .1))) if self.seen() and len(self.seen()) > 1 else sleep(min(s, .1))):
            said, got, why = self.lane(go=['--go'], stop=stop, store=self.root / 'lane/second', heed=lambda said: (stop.write_text(''), '')[1])
        self.assertRegex(why, '^Failed: .*told it to stop')
        self.assertEqual([p.name for p in self.engine.glob('running-*') if self.lives(p)], [])
        self.assertEqual(self.left(), ['beside.txt', 'queue', 'slots.txt'])
        self.assertEqual({json.loads(r)['ended'] for p in (self.locks / 'measured').glob('*') for r in p.read_text().splitlines()} - {''}, {'ended'})     # no words that may name a file

    CHILD = '''
import json
from bench import fills
whole.window_gb = lambda size, planes: .001
pace.IDLE_S = pace.IDLE_LOOK_S = .1
its = json.loads(sys.argv[1])
fills.fill('one', its.pop('folder'), go=True, **its)
print('through', flush=True)
'''

    def test_f4_and_h2_the_engine_is_the_scripts_own_and_dies_with_it(self):
        """Killed while it waits, when it has just made its engine, while the engine runs, and while the rows are written."""
        self.call = self.quiet_pc()
        (self.engine / 'hold').write_text('')
        keeps = {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in (self.locks / 'beside.txt',)}
        made = 'import subprocess\nreal = subprocess.Handle\ndef stay(its):\n    if "--keep-window" in str(sys._getframe(1).f_locals.get("args")):\n' \
               '        print("made", flush=True)\n        time.sleep(3600)\n    return real(its)\nsubprocess.Handle = stay\n'
        writes = 'def learn(*a):\n    print("made", flush=True)\n    time.sleep(3600)\nwhole.learn = learn\n'
        for n, (when, first) in enumerate((('while it waits', 'pace.room = lambda: (30., 200.)\n'), ('just made', made), ('while it runs', ''), ('while rows are written', writes))):
            with self.subTest(when):
                if 'rows' not in when:
                    (self.engine / 'hold').write_text('')
                for p in self.engine.glob('running-*'):
                    p.unlink()
                p = self.child(first + self.CHILD, json.dumps({k: str(v) if isinstance(v, Path) else v for k, v in self.call.items()} |
                                                              {'folder': str(self.root / when.replace(' ', '-')), 'wait': True}))
                if 'waits' in when:
                    self.until(lambda: pace.wholes(self.locks) or p.poll() is not None)
                elif 'runs' in when:
                    run, = self.until(lambda: list(self.engine.glob('running-stack-*')) or (p.poll() is not None and self.fail(''.join(p.said))))
                    parents = [q.pid for q in psutil.Process(int(run.name.split('-')[2])).parents()]
                    self.assertIn(p.pid, parents[:3])                                   # the made-up engine lies behind a .cmd
                else:
                    self.until(lambda: any('made' in line for line in p.said) or p.poll() is not None)
                self.assertIsNone(p.poll(), ''.join(p.said))
                p.kill()
                p.wait()
                end = time.time() + 20
                while self.lives_here() and time.time() < end:
                    time.sleep(.1)
                left = self.lives_here()
                for pid in left:                                                        # what this test itself has started
                    with contextlib.suppress(psutil.Error):
                        psutil.Process(pid).kill()
                self.assertEqual(left, [])
                (self.engine / 'hold').unlink(missing_ok=True)                          # nothing of it keeps the next one back, and that clears it away
                said, got = self.wait_for(lambda: bench.window(self.stack, at=(8 + 16 * n, 8), size=16, turn=0))
                self.assertIsNotNone(got, said)
                self.assertEqual((self.left(), list(self.locks.glob('whole/*.txt'))), (['beside.txt', 'queue', 'slots.txt'], []))
                self.assertEqual({p: (p.read_bytes(), p.stat().st_mtime_ns) for p in keeps}, keeps)

    def test_h3_the_trace_names_nobody(self):
        self.call = self.quiet_pc()
        (self.locks / 'floor.txt').write_text('35')
        with mock.patch.object(pace, 'TRACE_S', .1):
            said, got, why = self.lane(go=['--go'])
        self.assertEqual(why, '', said)
        trace = '\n'.join(p.read_text() for p in (self.root / 'lane/store-one/home/attended').glob('*.txt'))
        self.assertRegex(trace, r' runs +room 200\.0 .* floor 35 list 1')
        rows = ''.join(p.read_text() for p in (self.locks / 'measured').glob('*'))
        self.assertIn('"keeper": "floor 35 list 1"', rows)
        for name in ('planted', 'mai', 'k7'):
            self.assertNotRegex(trace + rows, rf'(?<![a-z0-9]){name}(?![a-z0-9])')

    def test_no_code_writes_what_the_keeper_wrote(self):
        """Every door is walked once, and a refused one too: the bytes, the time and the place in the folder of all three files are as they were."""
        self.call = self.quiet_pc()
        program, _ = self.maker()
        files = {self.locks / 'floor.txt': b'35\r\n', self.locks / 'burst.txt': b'11\r\n', self.locks / 'beside.txt': b'planted-work\r\n'}
        for p, data in files.items():
            p.write_bytes(data)
            os.utime(p, (1e9, 1e9))
        seen = lambda: {p: (p.read_bytes(), p.stat().st_mtime_ns, p.stat().st_ino) for p in self.locks.glob('*.txt')}
        before = seen()
        words = [self.program, 'stack', self.shots, '--keep-window', '0,0,16,16,0', '--window-store', self.store]
        doors = {'window': self.window, 'fold': lambda: render.fold(self.shots, program=program), 'run': lambda: render.run('job', 1, words),
                 'attend': lambda: bench.attend(lambda: self.window(40)), 'fill': lambda: self.lane(go=['--go']), 'fill, only looking': self.lane,
                 'queue': lambda: pace.standing(self.locks), 'sweep': lambda: pace.sweep(self.locks, lambda text: None), 'ended': lambda: self.lane(go=['--go'], heed=lambda said: 'no', store=self.root / 'x')}
        for name, door in doors.items():
            with self.subTest(name):
                self.wait_for(door)
                self.assertEqual(seen(), before)
        (self.locks / 'floor.txt').write_text('much')
        before = seen()
        for name, door in doors.items():
            with self.subTest(name + ', and the floor is broken'):
                with contextlib.suppress(ValueError, RuntimeError, render.Refused):
                    self.wait_for(door)
                self.assertEqual(seen(), before)

    def test_heed_wants_a_function(self):
        with self.assertRaisesRegex(TypeError, 'heed is a function'):
            bench.attend(self.window, heed='blue')


if __name__ == '__main__':
    unittest.main(verbosity=2)
