"""One heavy job of lane qf-pitcard (a copy of tb3-window's job2.py; only the folder and the time limit are changed) with the card to itself: it starts when ALL THREE slot folders are absent.

  python -B job2.py run <name> <GB of free memory to start> [--dry] -- <command ...>
  JOB_COMMIT_ROOM=GB     it also waits for so much commit room
  JOB_WAIT_MIN=minutes   it waits so long in all, then starts nothing, takes its ticket away and ends with 3
  JOB_QUIET_MARK=text    a quiet flag that holds this text is the root's own, raised FOR this job. It does not stop the job, and while it stands
                         the job's ticket is 00000000-000000-root-<name>.txt, before every dated one: the lanes' tickets stay in the queue while
                         they are paused. Any other flag stops the job. Without a flag it queues by its time.
Its ticket must be the first. It takes gpu.lock (owner.txt names this process), looks at the other two once more, and gives gpu.lock back if one
appeared. It ends its own job under 10 GB of free memory or after 12 minutes (JOB_LIMIT_MIN) (job.py's `go`), and writes to log/<name>.log and log/ledger.txt.
On every way out it ends what it started and removes its own ticket and lock, each only while it still holds this job's own text."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import os, pathlib, signal, subprocess, time
import psutil
sys.path.insert(0, 'G:/strehl-work/qf-pitcard/whole')
import job, pace
if os.environ.get('JOB_LOCKS'):                              # a made lock folder, for tests only
    job.LOCKS = pathlib.Path(os.environ['JOB_LOCKS']); job.LOCK, job.QUEUE, job.QUIET = job.LOCKS / 'gpu.lock', job.LOCKS / 'queue', job.LOCKS / 'quiet.flag'
SLOTS = [job.LOCKS / n for n in ('gpu.lock', 'gpu2.lock', 'gpu3.lock')]
MARK = os.environ.get('JOB_QUIET_MARK', '')


def flag():
    """None without a quiet flag, 'root' for the one that the root raised for this job, 'other' for any other."""
    try:
        return 'root' if MARK and MARK in job.QUIET.read_text('utf-8', errors='replace') else 'other'
    except FileNotFoundError:
        return None
    except OSError:
        return 'other'


def taken():
    return [s.name for s in SLOTS if s.exists()]


class Ticket:
    """A ticket of this job; `first` says whether it stands before every dated one. It is removed only while it holds its own text."""

    def __init__(self, tag, first):
        self.first, why = first, ' (a whole job of the root, started under its quiet flag)' if first else ''
        self.file = job.QUEUE / (f'00000000-000000-root-{tag}.txt' if first else f'{time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())}-{job.LANE}-{os.getpid()}.txt')
        self.text = f'{job.LANE} {tag}{why}\n{pace.born()}\n'
        ready = self.file.with_suffix(f'.{os.getpid()}'); ready.write_text(self.text, 'utf-8')
        try:
            ready.rename(self.file)                              # refused where one of that name stands
        except OSError:
            pace.away(ready); self.text = None

    def mine(self):
        try:
            return self.text is not None and self.file.read_text('utf-8') == self.text
        except OSError:
            return False

    def drop(self):
        if self.mine():
            pace.away(self.file)


def acquire(tag, need):
    ticket = text = short = None; since = time.monotonic()
    try:
        while True:
            f = flag()
            if time.monotonic() - since > 60 * job.WAIT:
                job.note(f'{tag}: GAVE UP after {job.WAIT:g} minutes, nothing was started: {job.gb():.1f} GB free of {need:g}, commit room {job.commit():.1f} of '
                         f'{job.ROOM:g}, slots taken {taken()}, quiet flag {f}, tickets before it {pace.turns(job.QUEUE, job.note).index(ticket.file.name) if ticket and ticket.mine() else "?"}'); sys.exit(3)
            if ticket is None or not ticket.mine() or ticket.first != (f == 'root'):
                if ticket: ticket.drop()
                ticket, short = Ticket(tag, f == 'root'), None
            if ticket.mine() and pace.turns(job.QUEUE, job.note)[:1] == [ticket.file.name] and not taken() and f != 'other':
                if job.gb() >= need and job.commit() >= job.ROOM:
                    text = pace.enter(job.LOCKS, job.LANE, tag)
                    if text and taken() == ['gpu.lock'] and flag() == f:
                        return ticket, text
                    if text:
                        pace.drop(None, job.LOCK, text); text = None
                elif f != 'root':                                # under the root's flag nobody waits behind it
                    short = short or time.time()
                    if time.time() - short > 90:
                        ticket.drop(); ticket = None
                        job.note(f'{tag}: {job.gb():.1f} GB free, {need:g} needed, commit room {job.commit():.1f} of {job.ROOM:g}; ticket to the back')
            else:
                short = None
            time.sleep(3)
    except BaseException:
        release((ticket, text))
        raise


def release(held):
    """End what this process started and is still there, then give back the lock and the ticket, each only if it is still this job's own."""
    left = psutil.Process().children(recursive=True)
    for c in left:
        try: c.kill()
        except psutil.Error: pass
    psutil.wait_procs(left, 20)
    ticket, text = held
    if text: pace.drop(None, job.LOCK, text)
    if ticket: ticket.drop()


job.acquire, job.release = acquire, release
signal.signal(signal.SIGBREAK, signal.default_int_handler)      # Ctrl+Break leaves by the same door
if __name__ == '__main__':
    a = sys.argv[1:]; i = a.index('--'); assert a[0] == 'run'
    tag, need, cmd = a[1], float(a[2]), a[i + 1:]
    work = job.G / 'work' / tag; work.mkdir(parents=True, exist_ok=True)
    env = job.base_env(work); env['STREHL_CACHE_DIR'] = str(job.G / 'cache-fold')
    if '--dry' in a[:i]:
        print(f'DRY {tag}: it would wait {job.WAIT:g} min for {need:g} GB free (now {job.gb():.1f}) and commit room {job.ROOM:g} (now {job.commit():.1f}); '
              f'slots taken now {taken() or "none"}; {len(list(job.QUEUE.glob("*.txt")))} tickets; quiet flag {flag()}; ends under 10 GB free or after {job.LIMIT / 60:g} min', flush=True)
        sys.exit(subprocess.run([*cmd, '--dry'], env=env).returncode)
    r = job.go(tag, need, cmd, env, job.G / f'log/{tag}.log')
    sys.exit(0 if r['exit'] == 0 and not r['stopped'] else 1)
