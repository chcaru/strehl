"""What a job that reads a whole stack will take: memory, time, and room for the window that it keeps. No call lives here.

A new window and a whole render have the engine read every shot once. `foretell` says beforehand what that takes, from what
the capture's own journal says and from what was MEASURED. `pace.whole` waits for it, one such job at a time.
"""
import collections
import json
import os
import pathlib

# The most that was MEASURED on 2026-12-24 and 26: 131 to 182 planes of four shots of 60 million pixels, on one PC with a card.
# One run each, so another may take more. The count of planes made no difference that could be seen.
# (planes with a shorter exposure too, every shot read twice): (GB of its own, GB of it in use at once, minutes)
MEASURED = {(False, False): (24., 8., '1 to 2'), (True, False): (34., 16., '1.5 to 3'),
            (False, True): (30., 13., '2 to 3'), (True, True): (40., 21., '2 to 4')}
LEFT = 10., 1.                              # GB of free memory under which a job is ended, and what is asked over that
SPARE = 8.                                  # GB that the PC can still promise to others when the job has all of its own: BENCH_SPARE_GB
HEAVY = 1e9                                 # bytes of shots. A stack of less is a small job, as the made stack is
SHOTS = ('.arw', '.straw')

Cost = collections.namedtuple('Cost', 'planes short twice private room free minutes said')
Cost.__doc__ = """`planes` of the stack, None if nobody wrote it down; `short`: do some have a shorter exposure too, None if not known;
`twice`: is every shot read twice. `private`: GB of memory that the job makes its own at the peak. It starts when the PC can still
promise `room` GB and `free` GB are free. `minutes` in words. `said`: what BENCH_NEED_GB says, or None."""


def asked(name='BENCH_NEED_GB', least=1e-9):
    """The number of GB in this variable, or None."""
    said = os.environ.get(name)
    if not said:
        return None
    try:
        need = float(said)
    except ValueError:
        need = -1
    if not least <= need < float('inf'):
        raise ValueError(f'{name} is {said!r}, and that is no number of GB: 20 or 12.5 is one. Nothing was started')
    return need


def planes_of(stack):
    """(how many planes, does any have a shorter exposure), from the journal that the rig wrote; (None, None) without one."""
    planes, short = set(), False
    try:
        with open(pathlib.Path(stack) / 'events.jsonl', encoding='utf-8', errors='replace') as rows:
            for row in rows:
                if '"files"' not in row:
                    continue
                try:
                    data = json.loads(row)['data']
                    for f in data['response']['files']:
                        planes.add(f['plane'])
                        short |= (f.get('tier') or data.get('tier') or 'base') == 'highlight'
                except (ValueError, KeyError, TypeError):
                    continue                    # the last row of a run that is still being written, or one of another kind
    except OSError:
        pass
    return (len(planes), short) if planes else (None, None)


def twice(settings):
    """Whether these settings, of a render or a whole recipe, have every shot read twice."""
    if not isinstance(settings, dict):
        return False
    return any(k in ('pits', 'STREHL_PYRAMID_PITS') and str(v).strip() == 'two-reads' or twice(v) for k, v in settings.items())


def foretell(stack, settings=None):
    planes, short = planes_of(stack)
    two = twice(settings or {})
    private, used, minutes = MEASURED[short is not False, two]      # not known: as if it had them, for that takes more
    said = asked()
    spare = asked('BENCH_SPARE_GB', 0)
    room, free = (said, said) if said else (private + (SPARE if spare is None else spare), used + sum(LEFT))
    return Cost(planes, short, two, private, room, free, minutes, said)


def words(cost):
    """What will be read, and what it takes."""
    what = f'{cost.planes} planes' if cost.planes else 'how many planes nobody wrote down'
    what += {True: ', some with a shorter exposure too', False: '', None: ', nor whether some have a shorter exposure'}[cost.short]
    return (f'{what}{", every shot twice" if cost.twice else ""}. That took up to {cost.private:.0f} GB of memory and {cost.minutes} '
            'minutes where it was measured')


def window_gb(size, planes):
    """GB on the disk of a window `size` wide, a little too much rather than too little. At an edge of the picture it is less. The engine
    keeps 448 of its samples round the place, each two pixels wide, and begins at a multiple of 128; 29 bytes a sample and plane were
    MEASURED on twelve windows, 28.3 to 29.7."""
    return 29.5e-9 * planes * (size / 2 + 1000) ** 2


def shots(stack):
    return sum(p.suffix.lower() in SHOTS for p in pathlib.Path(stack).iterdir())
