"""Candidate 21: a guard beside the night runner (pid given). The root's rule: if the CPU-fold part's three attempts
run out, no timing part may start. The runner goes on to the next part in that case, so this guard stops the runner
(and its child processes, by pid) as soon as night21.log says "cpu-fold: three attempts incomplete", or at 03:00 if
the session is not complete, and writes why. It exits when the runner ends.

    python -I guard21.py <runner pid>
"""
import pathlib
import sys
import time

import psutil

LOG = pathlib.Path(r'C:\strehl-scratch\impl\integration\c21\night21.log')
pid = int(sys.argv[1])


def stop(why):
    try:
        p = psutil.Process(pid)
        for q in p.children(recursive=True)[::-1] + [p]:
            try:
                q.kill()
            except psutil.Error:
                pass
    except psutil.Error:
        pass
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write('%s GUARD stopped the runner (pid %d): %s\n' % (time.strftime('%Y-%m-%d %H:%M:%S'), pid, why))


while psutil.pid_exists(pid):
    text = LOG.read_text(encoding='utf-8', errors='replace')
    if 'cpu-fold: three attempts incomplete' in text:
        stop('the CPU-fold part ran out of attempts; no timing part may start')
        break
    if text.rstrip().endswith(' end'):
        break
    if '0300' <= time.strftime('%H%M') < '0600':
        stop('03:00 reached and the session is not complete')
        break
    time.sleep(5)
