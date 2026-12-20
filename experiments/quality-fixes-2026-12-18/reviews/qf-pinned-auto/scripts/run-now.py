"""One job out of turn under the root's quiet flag (the root named this lane for its first ruling, 2026-12-20).

  python -I run-now.py <batch file>

As run.py, except that the quiet flag and the queue order do not hold it back: it waits only for the GPU lock
to be free, takes it, checks memory and the owner probe as run.py does, runs the batch's jobs and releases the
lock after each.
"""
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import run  # noqa: E402


def acquire(tag, need_gb):
    run.QUEUE.mkdir(parents=True, exist_ok=True)
    ticket = run.QUEUE / ('%s-qf-review-pinned-auto.txt' % time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()))
    ticket.write_text('qf-review-pinned-auto %s (out of turn, root quiet flag)\n' % tag)
    while True:
        if not run.LOCK.exists():
            try:
                run.LOCK.mkdir()
                break
            except FileExistsError:
                pass
        time.sleep(5)
    (run.LOCK / 'owner.txt').write_text('qf-review-pinned-auto %s %s (out of turn)\n' % (
        tag, time.strftime('%Y-%m-%d %H:%M:%S')))
    while True:
        i, w = run.idle()
        fg = run.free_gb()
        if i >= 300 and w == 0 and fg >= need_gb:
            return ticket
        run.note('%s lock held, waiting: idle_s %d wow %d available %.1f GB' % (tag, i, w, fg))
        time.sleep(30)


run.acquire = acquire
if __name__ == '__main__':
    sys.exit(run.main(sys.argv[1]))
