"""Runs every set of the bench that skips tests where no built program is named, with one named, and says which failed.

    python experiments/agent-toolbox-build/with-a-program.py            # all of them
    python experiments/agent-toolbox-build/with-a-program.py help m1    # these alone
    python experiments/agent-toolbox-build/with-a-program.py --no-wait  # end instead of waiting

Without a program these sets pass and skip what they cannot ask. So a page whose example no longer runs, or a test that the
engine would answer with no, stands on main unseen. Run this before a merge that touches the bench, and after it.

It needs, and refuses to begin without:
  BENCH_PROGRAM   a strehl built from this source         BENCH_HISTORY   a strehl-history built from it
  BENCH_STORE     a folder that exists, for a store       BENCH_LOCKS     the folder of the turns on the graphics card
  LOCALAPPDATA, APPDATA, TEMP, TMP   four scratch folders of your own that exist, none of them the person's
Both programs must be built from the tree that is asked, or from one with the same `crates`. The history's above all: its file and
its words change with it, and `test-history.py` fails with an older one, as `scripts/bench/history.py` would.

Before each set it looks at quiet.flag in BENCH_LOCKS and at the memory. While the flag stands, or under 12 GB are free or can be promised,
no set starts: it waits, and says why once a minute. With --no-wait it ends there, with 3 and the reason. A set that runs already is not
stopped by a flag that comes later: it goes on to its end, and its own jobs on the card wait as every job does.

A set that finds too little memory on this PC skips what needs it, and says so. That is neither well nor a fault: its line begins with
SKIPPED, the last line counts it aloud, and nothing is known of what it did not ask. Run that set again by its name when there is room.

It prints one line a set: how many tests ran, failed and were skipped, the minutes, and the most memory that the set and all
that it started had asked for at once. Under it stand the names of what failed. What a set said goes to with-a-program/ in TEMP,
and beside it <set>.pid holds the number of its process: to end a run early stop that one and the one of this program.
It ends with 1 if a set failed, or if one skipped for want of a program or of room, with 2 if it could not begin, with 3 as said above, else
with 0. One set runs at a time.

Its first whole run, 2026-12-28, on a PC that other lanes used too: 28 minutes for 11 sets, `test-help.py` 9 of them. At its peak
3.5 GB asked for (`test-bench-m1.py`), and 0.5 GB on the card, counted with everybody else's. All stacks in it are made ones, so it
opens no place of a photograph. It may run beside a lane's work: it takes its turns on the card as a lane does. Two sets take none,
`test-bench-p1.py` and `test-bench-compose.py`: they put BENCH_LOCKS away. Not beside a timing.
Two tests stay skipped for other reasons: one wants BENCH_JOINED, a joined window of a real stack, one BENCH_HISTORY_BEFORE.
"""
import os
from pathlib import Path
import re
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parents[2]
# Found by looking for skips on BENCH_PROGRAM and BENCH_HISTORY in scripts/test-*.py; `lacking` says when a new set does it.
SETS = ('help', 'bench-arrays', 'bench-m1', 'bench-p1', 'bench-apart', 'bench-arms', 'bench-compose', 'bench-finish', 'bench-gaps', 'bench-judge', 'bench-replay', 'bench-rule',
        'bench-panes', 'bench-withstack', 'history', 'shelf')
OTHERS = ('history-file',)                      # skips only for BENCH_HISTORY_BEFORE, an older program that few have
FILES, FOLDERS, OWN = ('BENCH_PROGRAM', 'BENCH_HISTORY'), ('BENCH_STORE', 'BENCH_LOCKS'), ('LOCALAPPDATA', 'APPDATA', 'TEMP', 'TMP')
NEED_GB = 12                                    # as the rules of this PC ask before a run
WANTS = re.compile(r"skipped .*(?:BENCH_PROGRAM|BENCH_HISTORY\b(?!_BEFORE)|no strehl\b)")
ROOM = re.compile(r"skipped .*NOT RUN: no room\.")
SKIPS = re.compile(r"skip\w*\(.*(?:PROGRAM\b|BENCH_HISTORY\b)|SkipTest\(.*BENCH_HISTORY\b")


def lacking():
    """What is wrong before anything runs, in words."""
    out = [f'{n} names no file' for n in FILES if not Path(os.environ.get(n) or 'none').is_file()]
    out += [f'{n} names no folder' for n in (*FOLDERS, *OWN) if not Path(os.environ.get(n) or 'none').is_dir()]
    home = Path(os.environ.get('USERPROFILE') or Path.home()).resolve() / 'AppData'
    out += [f"{n} is the person's own: give a scratch folder" for n in OWN if os.environ.get(n) and Path(os.environ[n]).resolve().is_relative_to(home)]
    known = {f'test-{n}.py' for n in SETS + OTHERS}
    out += [f'{f.name} skips for want of a program too: add it to SETS' for f in sorted((HERE / 'scripts').glob('test-*.py'))
            if f.name not in known and SKIPS.search(f.read_text(encoding='utf-8'))]
    return out


def asked_for(process):
    """GB that a program and all that it started have asked for."""
    import psutil
    total = 0
    try:
        family = [process, *process.children(recursive=True)]
    except psutil.Error:
        return 0
    for one in family:
        try:
            m = one.memory_info()
            total += getattr(m, 'private', m.rss)
        except psutil.Error:
            pass
    return total / 1e9


def card():
    """MB in use on the whole graphics card, by everybody; None where nothing says so."""
    try:
        return int(subprocess.run(['nvidia-smi', '--query-gpu=memory.used', '--format=csv,noheader,nounits'], capture_output=True, text=True, timeout=20).stdout.split()[0])
    except (OSError, ValueError, IndexError, subprocess.TimeoutExpired):
        return None


def hinders():
    """Why no set may start now, in words; '' where one may."""
    from bench import pace
    root = Path(os.environ['BENCH_LOCKS'])
    pace.sweep(root, lambda line: print(line, flush=True))      # the sign of a job that was killed keeps nobody back
    if (root / 'quiet.flag').exists():
        return f'this PC is kept quiet: {pace._flag_says(root)}'
    free, promised = pace.available(), pace.room()[0]
    if min(free, promised) < NEED_GB:
        return f'{free:.1f} GB of memory are free and {promised:.1f} can still be promised to programs, and a set wants {NEED_GB} of both'
    return ''


def may_start(name, wait):
    """Waits until a set may start, and says why once a minute. Without `wait`: whether it may."""
    said = None
    while why := hinders():
        if not wait:
            print(f'test-{name}.py was not started: {why}', flush=True)
            return False
        if said is None or time.monotonic() - said >= 60:
            said = time.monotonic()
            print(f'test-{name}.py waits: {why}', flush=True)
        time.sleep(5)
    return True


def run(name, logs):
    """One set, to its end: 'well', 'FAILED', or 'SKIPPED' where it did so for want of room."""
    import psutil
    log, began, most, before, high, looked = logs / f'{name}.log', time.monotonic(), 0, card(), 0, 0
    with open(log, 'w', encoding='utf-8') as f:
        child = subprocess.Popen([sys.executable, '-B', str(HERE / f'scripts/test-{name}.py'), '-v'], cwd=HERE, stdout=f, stderr=subprocess.STDOUT)
        (logs / f'{name}.pid').write_text(str(child.pid))
        process = psutil.Process(child.pid)
        while child.poll() is None:
            most = max(most, asked_for(process))
            if time.monotonic() - looked > 5:
                looked, high = time.monotonic(), max(high, card() or 0)
            time.sleep(.5)
    said = log.read_text(encoding='utf-8', errors='replace')
    ran = re.findall(r'^Ran (\d+) tests? in', said, re.M)
    count = lambda word: sum(int(n) for n in re.findall(rf'\b{word}=(\d+)', (re.findall(r'^(?:OK|FAILED).*$', said, re.M) or [''])[-1]))
    failed, want, room = count('failures') + count('errors'), len(WANTS.findall(said)), len(ROOM.findall(said))
    sound = child.returncode == 0 and bool(ran) and int(ran[-1]) > 0 and not failed and not want
    how = 'FAILED' if not sound else 'SKIPPED' if room else 'well'
    beside = '' if before is None else f', card +{max(high - before, 0) / 1000:.1f} GB with all others on it'
    print(f'{how:7} test-{name}.py: {ran[-1] if ran else 0} ran, {failed} failed, {count("skipped")} skipped, '
          f'{(time.monotonic() - began) / 60:.1f} min, {most:.1f} GB{beside}', flush=True)
    for line in dict.fromkeys(re.findall(r'^(?:FAIL|ERROR): .*$', said, re.M)):
        print('    ' + line)
    if want:
        print(f'    {want} skipped for want of a program, though one is named')
    if room:
        why = re.search(r'NOT RUN: (no room[^"\n]*?)\W*$', said, re.M)[1]
        print(f'    {room} skipped for want of room: nothing is known of what they ask. {why}')
    if not ran:
        print(f'    it never came to its tests: exit {child.returncode}, see {log.name}')
    return how


def main(given):
    wait, given = '--no-wait' not in given, [n for n in given if n != '--no-wait']
    wrong = lacking()
    names = [n if n in SETS else f'bench-{n}' for n in given] or list(SETS)
    wrong += [f'no such set: {n}. There are {", ".join(SETS)}' for n in names if n not in SETS]
    if wrong:
        print('Nothing was run. ' + '. '.join(wrong) + '.', file=sys.stderr)
        return 2
    sys.path.insert(0, str(HERE / 'scripts'))                   # for the bench's own words of the flag
    from bench import closed
    logs = Path(os.environ['TEMP']) / 'with-a-program'
    closed.refuse(logs)
    logs.mkdir(exist_ok=True)
    began = time.monotonic()
    how = []
    for n in names:
        if not may_start(n, wait):
            print(f'{how.count("well")} of {len(names)} sets well, {len(names) - len(how)} NOT STARTED ({", ".join(names[len(how):])}), '
                  f'{(time.monotonic() - began) / 60:.0f} min.')
            return 3
        how.append(run(n, logs))
    short = [n for n, h in zip(names, how) if h == 'SKIPPED']
    print(f'{how.count("well")} of {len(how)} sets well, ' + (f'{len(short)} SKIPPED FOR WANT OF ROOM ({", ".join(short)}), ' if short else '') +
          f'{(time.monotonic() - began) / 60:.0f} min.')
    return 0 if set(how) == {'well'} else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
