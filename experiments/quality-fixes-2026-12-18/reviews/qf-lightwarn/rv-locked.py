"""Review of qf-lightwarn (the lane's lw-locked.py): one command under the shared lock (a queue ticket, then gpu.lock), given back when it ends.

    python -I rv-locked.py <tag> <limit seconds> <log> -- <command> [<arg> ...]

Uses run-rv.py's acquire and release (first in the queue, no quiet flag, 27 GB
available). The command runs with this process's environment; its output goes to <log>; it is stopped (by its own
pid and children, never anything else) past <limit seconds>, which is at most 840 (the lock is given back within 15
minutes). Prints the command's exit code and wall time.
"""
import importlib.util
import pathlib
import subprocess
import sys
import time

import psutil

HERE = pathlib.Path(__file__).parent
spec = importlib.util.spec_from_file_location('R', HERE / 'run-rv.py')
R = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R)


def main():
    tag, limit, log = sys.argv[1], min(int(sys.argv[2]), 840), pathlib.Path(sys.argv[3])
    cmd = sys.argv[sys.argv.index('--') + 1:]
    before = set(R.QUEUE.glob('*-qf-review-lightwarn.txt'))
    try:
        ticket = R.acquire(tag)
    except BaseException:
        for t in set(R.QUEUE.glob('*-qf-review-lightwarn.txt')) - before:  # this call's own ticket only
            t.unlink(missing_ok=True)
        raise
    t0 = time.time()
    try:
        with open(log, 'ab') as out:
            out.write(('\n== %s %s\n' % (time.strftime('%Y-%m-%d %H:%M:%S'), ' '.join(cmd))).encode())
            out.flush()
            p = subprocess.Popen(cmd, stdout=out, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
            try:
                code = p.wait(timeout=limit)
            except subprocess.TimeoutExpired:
                proc = psutil.Process(p.pid)
                for q in ([proc] + proc.children(recursive=True))[::-1]:
                    try:
                        q.kill()
                    except psutil.Error:
                        pass
                code = 'stopped at the limit'
    finally:
        R.release(ticket)
    print('%s exit %s wall %.1f s' % (tag, code, time.time() - t0), flush=True)
    sys.exit(code if isinstance(code, int) else 3)


if __name__ == '__main__':
    main()
