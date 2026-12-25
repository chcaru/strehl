"""Every Python job of mine: ends itself before 5.7 GB, and writes its peak down when it ends."""
import atexit, os, sys, threading, time
def _look():
    import psutil
    p = psutil.Process()
    while True:
        m = p.memory_info()
        if max(m.rss, m.private) > 5.7 * 2**30:
            open('G:/strehl-work/qf-review-pitfit/peak.txt', 'a').write('ENDED at 5.7 GB: %s\n' % ' '.join(sys.argv)); os._exit(77)
        time.sleep(.05)
def _tell():
    import psutil
    m = psutil.Process().memory_info(); open('G:/strehl-work/qf-review-pitfit/peak.txt', 'a').write('%-60s working set %.2f GB, private %.2f GB\n' % (' '.join(sys.argv)[-60:], m.peak_wset / 2**30, m.peak_pagefile / 2**30))
threading.Thread(target=_look, daemon=True).start(); atexit.register(_tell)
