"""Runs a command while a lock is held and gives it back whatever happens.
    python -B hold.py build|gpu <log> <folder to run in> <command> ...      env from hold.env()"""
import ctypes, os, pathlib, shutil, subprocess, sys, time
LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
MINE = pathlib.Path('G:/strehl-work/qf-review-joinblack')


class Memory(ctypes.Structure):
    _fields_ = [('size', ctypes.c_ulong), ('load', ctypes.c_ulong)] + [(n, ctypes.c_ulonglong) for n in ('all', 'free', 'limit', 'room', 'a', 'b', 'c')]


def memory():
    m = Memory(size=ctypes.sizeof(Memory))
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.free / 2 ** 30, m.room / 2 ** 30


class Hold:
    def __init__(self, which, word):
        self.lock, self.which, self.word = LOCKS / (which + '.lock'), which, word

    def __enter__(self):
        ticket, said = None, False
        if self.which == 'gpu':
            ticket = LOCKS / 'queue' / (time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()) + '-qf-review-joinblack-%d.txt' % os.getpid())
            ticket.write_text('qf-review-joinblack ' + self.word)
        try:
            while True:
                free = not (LOCKS / 'quiet.flag').exists() and (ticket is None or min(p.name for p in (LOCKS / 'queue').glob('*.txt')) == ticket.name)
                if free:
                    try:
                        self.lock.mkdir()
                        break
                    except FileExistsError:
                        pass
                if not said:
                    print('waiting for the', self.which, 'lock', flush=True); said = True
                time.sleep(.4)
        finally:
            if ticket is not None:
                ticket.unlink(missing_ok=True)
        (self.lock / 'owner.txt').write_text('qf-review-joinblack %s pid %d %s\n' % (self.word, os.getpid(), time.strftime('%Y-%m-%d %H:%M:%S')))
        return self

    def __exit__(self, *a):
        shutil.rmtree(self.lock)


def env(**more):
    e = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_')}
    s = str(MINE / 'local'); os.makedirs(s, exist_ok=True)
    e.update(LOCALAPPDATA=s, TEMP=s, TMP=s, CARGO_INCREMENTAL='0', CARGO_TARGET_DIR=str(MINE / 'target'), PATH=os.path.expanduser('~/AppData/Local/bin/NASM;') + e['PATH'],
             STREHL_CAPTURES='G:\\no-such-folder', STREHL_FOURSHOT_CAPTURES='G:\\no-such-folder', STREHL_DECODE_THREADS='4', STREHL_READ_AHEAD_MB='2048', STREHL_PYRAMID_WORKERS='2')
    e.update(more)
    return e


if __name__ == '__main__':
    which, log, folder, *cmd = sys.argv[1:]
    own = dict(a.split('=', 1) for a in cmd if a.split('=')[0].startswith('STREHL_')); cmd = [a for a in cmd if not a.split('=')[0].startswith('STREHL_')]
    while which == 'build' and memory()[1] < 18:                                   # waits before it takes the lock, not with it
        time.sleep(5)
    with Hold(which, ' '.join(cmd)[:60]):
        if which == 'build' and memory()[1] < 12:
            sys.exit('commit room %.1f GB: not begun' % memory()[1])
        with open(log, 'w') as f:
            r = subprocess.run(cmd, cwd=folder, env=env(**own), stdout=f, stderr=subprocess.STDOUT)
    print(which, 'exit', r.returncode, cmd)
    sys.exit(r.returncode)
