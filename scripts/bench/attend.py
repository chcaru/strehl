"""A job that reads a whole stack, attended: it waits no longer than you say, is watched while it runs, and is summed up in one line."""
import contextlib
import os
import pathlib
import threading
import time

import psutil

try:
    from . import pace, whole as reads
    from .help import call
except ImportError:                                 # render.py was run as a script, from this folder
    import pace
    import whole as reads

    def call(f):
        return f


class Watch:
    """One job of the engine while it runs. Called twice a second with the engine's programs it says why the job must end, or ''. At the
    end of its block it sums up in a line, and writes down what the job took where `kind` names what to compare it with."""

    def __init__(self, what, say, stack=None, kind=None, whole=True, free=None):
        self.what, self.say, self.stack, self.kind, self.whole, self.free = what, say, stack, kind, whole, free or pace.available
        self.began = self.last = time.monotonic()
        self.private, self.used, self.back, self.lowest, self.why, self.exit = 0., 0., 0., self.free(), '', None
        self.first = self.least = pace.room()[0]
        self.waited = pace._waited.get(threading.get_ident(), 0.) if whole else 0.
        self.guest, self.log = pace.guest(), None

    def __call__(self, programs):
        def held():
            now = 0
            for p in programs:
                with contextlib.suppress(psutil.Error):
                    now += getattr(m := p.memory_info(), 'private', m.rss)
            return now / 2 ** 30
        before, left, free = held(), pace.room()[0], self.free()
        after = held()
        if self.whole and abs(after - before) < .5:         # it grows by GB in a second at first, and that would look like a burst of others
            pace._noted(left + after)
        now, peak, used = max(before, after), 0, 0
        for p in programs:
            with contextlib.suppress(psutil.Error):
                m = p.memory_info()
                peak, used = peak + getattr(m, 'peak_pagefile', m.rss), used + getattr(m, 'peak_wset', m.rss)
        self.private, self.used = max(self.private, peak / 2 ** 30), max(self.used, used / 2 ** 30)
        self.least, self.lowest, t = min(self.least, left), min(self.lowest, free), time.monotonic()
        if left + now < self.first - pace.WANDER_GB:        # without the job this PC could promise less than when it began
            self.back += t - self.last
        self.last = t
        if self.guest:
            self.guest.write('runs', now)
        self.why = (f'{self.guest.stop} told it to stop' if self.guest and self.guest.told() else
                    f'under {pace.STOP_GB:.0f} GB of memory were free' if self.lowest < pace.STOP_GB else
                    f'it took longer than {pace.LIMIT_S / 60:.0f} minutes' if t - self.began > pace.LIMIT_S else
                    f'this PC could promise less than {pace.PROMISE_GB:.0f} GB more to programs' if self.whole and left < pace.PROMISE_GB else
                    self.guest.heard(self.log) if self.guest else '')
        return self.why

    def __enter__(self):
        return self

    def __exit__(self, kind, why, _):
        if not self.whole:
            return
        minutes = (time.monotonic() - self.began) / 60
        good = kind is None and not self.why and not self.exit
        took = {'how': 'well' if good else 'ended' if self.why else 'failed', 'why': self.why, 'exit': self.exit, 'minutes': round(minutes, 1),
                'waited_minutes': round(self.waited / 60, 1), 'private_gb': round(self.private, 1), 'least_room_gb': round(self.least, 1),
                'lowest_free_gb': round(self.lowest, 1), 'back_seconds': round(self.back)}
        if self.guest:
            self.guest.seen.append(took)
        how = ('it ended well' if good else f'it was ended: {self.why}' if self.why else
               'it failed' + (f' with {self.exit}' if self.exit else f': {type(why).__name__}' if why else ''))
        with contextlib.suppress(OSError, MemoryError):     # what the job made is worth more than a word about it
            self.say(f'  {self.what}: {how}. {minutes:.1f} minutes, after {self.waited / 60:.1f} of waiting. At its peak it had {self.private:.1f} GB. '
                     f'This PC could still promise {self.least:.1f} GB at the least. For {self.back:.0f} seconds another program had taken '
                     f'over {pace.WANDER_GB:g} GB more than at the start')
        if self.stack and self.kind and self.private and (good or self.why):
            why = 'ended' if self.why else ''               # not in its own words: they may name a file
            lost = reads.learn(self.stack, self.kind, {'private_gb': round(self.private, 2), 'used_gb': round(self.used, 2), 'minutes': round(minutes, 2),
                                                       'least_room_gb': round(self.least, 1), 'back_seconds': round(self.back), 'ended': why, 'keeper': pace.keepers().strip()})
            if lost:
                with contextlib.suppress(OSError, MemoryError):
                    self.say(f'  {self.what}: {lost}. The next forecast does not know of it')

    def seen(self):
        return {'seconds': round(time.monotonic() - self.began), 'private_gb': round(self.private, 1), 'lowest_free_gb': round(self.lowest, 1)}


@call
def attend(job, hours=8, *, beside=(), stop=None, trace=None, heed=None):
    """Runs a job on a whole stack: a limit to its wait, and one line on what it took.

    When: I start a new place or a whole render and go away. What became of it?
    Changes: nothing beside what the job does itself, and a small text file, the trace. Delete that file, and nothing of the call is left. It never asks.
    Group: Beside the calls
    Asked as: wait for a quiet PC, run it at night, leave it alone, unattended, overnight, start it later, watch a render, how long did it
        take, how much memory did it take, did it run, summary
    Arguments:
        job (a function without arguments): what opens the new place, or renders the stack.
        hours (a number): the longest that it may wait for its turn and its memory, 8 without it. What runs is not cut short by that.
            Less than half an hour is too short where this PC cannot promise 15 GB more than the job takes.
        beside (names of programs): a large build of something else, as beside=('cc1plus', 'link'). It waits until those have rested for ten
            minutes: none is new, none computes, their memory lies still. They may lie there for days, and nobody touches them.
            Where the keeper of this PC wrote such a list (beside.txt in the lock folder), every whole job heeds that by itself.
        stop (a file that is not there yet): as soon as somebody makes it the wait is over, or the whole job that runs is ended.
        trace (a file): where it writes a line every ten seconds, with the room, the free memory, the job's own and the load of the
            processor. Without it a new file under BENCH_HOME, else under BENCH_STORE. attend.trace says which.
        heed (a function of a text): gets all that the engine has said so far, twice a second. Words that it gives back end the job.
    Example:
        m = made_stack()                                 # so small a stack is no whole job: it says so
        w = attend(lambda: window(m.stack, at=m.places['pit'], size=200, store=m.store), hours=2)
        # of a real stack: attend(lambda: render.fold('beetle', switches={...}), hours=10)
        w.whole
    Gives: what the job gives. attend.last lists what each whole job in it took: 'how' ('well', 'ended' or 'failed'), 'why', 'exit', 'minutes',
        'waited_minutes', 'private_gb' at the peak, 'least_room_gb' that this PC could still promise, 'back_seconds'.
    Costs: what the job costs, and the wait. Every whole job waits like this and prints its line, attended or not: it starts at once where
        this PC can promise 15 GB more than the job takes. Else it looks on for half an hour, and starts with 3 GB more and all that
        other programs took and gave back at the most within that time, at a sparing pace where the program knows one: no pixel changes.
        A large program that lies still keeps nothing back. floor.txt in the lock folder is the least room that any whole job starts with.
        It is ended when less than 3 GB can be promised, and then it is not tried again.
        See python scripts/bench queue.
    Cannot: see a build that will begin a minute later, or that comes less often than each half hour. Give up a wait for a small job's
        turn, as a kept window's first fold is one. Watch a program that the job starts by itself; a thread of the job it does watch.
        Where the time is over it raises pace.TooLate, and where the file came pace.Stopped: nothing was started.
    Near: window, fold
    """
    if not callable(job):
        raise TypeError('attend: job is a function without arguments, as in attend(lambda: window(folder, at=(x, y))). What stands there has run already')
    if not 0 < hours < 1000:
        raise ValueError(f'attend: hours={hours!r} is no number of hours: 8 or .5 is one')
    if any(g.thread is threading.current_thread() for g in pace._guests):
        raise RuntimeError('attend: this runs inside another attend, and that one has the time')
    names = (beside,) if isinstance(beside, str) else tuple(beside)
    if not all(isinstance(n, str) and n.strip() for n in names):
        raise TypeError(f"attend: beside={beside!r} names no programs: beside=('cc1plus', 'link') does")
    if heed is not None and not callable(heed):
        raise TypeError('attend: heed is a function of a text, as in heed=lambda said: "it lies wrong" if "off by" in said else ""')
    stop = pathlib.Path(stop).resolve() if stop else None
    if stop and stop.exists():
        raise FileExistsError(f'attend: {stop} lies there already, and would stop it at once. Nothing was started. Take it away, or name another')
    if trace is None and (at := os.environ.get('BENCH_HOME') or os.environ.get('BENCH_STORE')):
        trace = pathlib.Path(at) / 'attended' / f'{time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())}-{os.getpid()}-{threading.get_ident()}.txt'
    if trace:
        reads.places()
        trace = pace.closed.refuse(pace.closed.safe(trace))
        reads.apart(trace.parent, 'the folder of the trace')
        trace.parent.mkdir(parents=True, exist_ok=True)
    its = pace.Guest(hours, names, stop, trace, heed)
    pace._guests.append(its)
    attend.trace = trace
    try:
        got = job()
        if not its.seen:
            print('attend: no whole stack was read here: it was there already, its shots are less than 1 GB in all, or another program did it', flush=True)
        return got
    except (pace.TooLate, pace.Stopped) as why:
        print(f'attend: {why}', flush=True)
        raise
    finally:
        pace._guests.remove(its)
        attend.last = its.seen


attend.last, attend.trace = [], None
