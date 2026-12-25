"""Does a frame of the window wait for the history while another program holds its lock (B1)?

python waits.py --exe <strehl-ui> --history-program <strehl-history> --run <made> --second-run <made>
                --catalog <projects.json> --out <fresh folder> [--hold 3] [--lines 10]

A running desktop, offscreen, on copies of two made photographs. A script drags and moves the picture while
an agent sends commands, and then while it sends the window from one photograph to the other and back. Before
each command this program takes the history's lock and holds it for `--hold` seconds. Then the frames are
read: from the start of a frame to its submission, on the window's own thread. No timing of the desktop: it
says only whether a frame stood still. The same is run with nobody at the lock, to tell a slow build from
a wait. Status 1: a frame took more than 50 ms with the lock held.
"""
import ctypes
import importlib.util
import json
import msvcrt
import sys
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve()
SCRIPTS = HERE.parents[3] / 'scripts'
spec = importlib.util.spec_from_file_location('smooth', SCRIPTS / 'check-history-smoothness.py')
smooth = importlib.util.module_from_spec(spec)
spec.loader.exec_module(smooth)
LINE = 50.0


def held(path, seconds):
    """The lock as the model takes it, for so many seconds; nothing if somebody else has it just now."""
    file = open(path, 'r+b')
    over, big = (ctypes.c_void_p * 4)(), ctypes.c_uint32(0xffffffff)
    handle = ctypes.c_void_p(msvcrt.get_osfhandle(file.fileno()))
    if not ctypes.windll.kernel32.LockFileEx(handle, 3, 0, big, big, ctypes.byref(over)):
        file.close()
        return False
    threading.Timer(seconds, file.close).start()
    return True


def main():
    args = sys.argv[1:]
    more = {name: float(args.pop(args.index(name) + 1)) for name in ('--hold', '--lines') if name in args}
    hold, lines = more.get('--hold', 3.0), int(more.get('--lines', 10))
    args = [a for a in args if a not in more]
    seen, holds = {}, [0]
    real_send, real_launch = smooth.Commander.send, smooth.one_launch

    def launch(*a):
        # Each launch of the arm that is on is run twice: free, then held.
        opts, way, *_, out, arm, program, count = a
        if arm != 'on':
            return real_launch(*a)
        for seconds in (0.0, hold):
            there = out.with_name(f'{out.name}-held-{seconds:g}')

            def send(self, session, request=None):
                if request and seconds:
                    for path in (there / 'fixture').rglob('*.strehl-history.jsonl'):
                        holds[0] += held(path, seconds)
                    time.sleep(0.05)
                return real_send(self, session, request)
            smooth.Commander.send = send
            wanted, smooth.worked = smooth.worked, lambda *_: True
            try:
                got = real_launch(*a[:-4], there, arm, program, count)
            finally:
                smooth.Commander.send, smooth.worked = real_send, wanted
            # Between two photographs there may be nothing to move, which the harness counts as a fault.
            frames = json.loads((there / 'trace.json').read_text(encoding='utf-8'))['records']
            long = [((f['submitted_ms'] or f['update_end_ms']) - f['begin_ms'], f['poll_ms']) for f in frames
                    if f['update_end_ms']]
            seen[way, seconds] = sorted(long, reverse=True)
        return got or 'read above'

    smooth.one_launch = launch
    smooth.verdict = lambda *_: (0, [])
    smooth.main([*args, '--ways', 'commands', 'leaving', '--pairs', '1', '--same', '1', '--lines', str(lines)])
    bad = len(seen) != 4 or not holds[0]
    for (way, seconds), long in seen.items():
        over = sum(ms > LINE for ms, _ in long)
        print(f'{way}, lock held {seconds:g} s: {len(long)} frames, the longest '
              f'{", ".join(f"{ms:.0f} ({poll:.0f} in poll)" for ms, poll in long[:4])} ms, {over} above {LINE:.0f}')
        bad |= bool(seconds and over)
    print(f'the lock was taken {holds[0]} times')
    return int(bad)


if __name__ == '__main__':
    sys.exit(main())
