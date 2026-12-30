"""One count with another width of the second rule of fold(inside=): python -B broad.py 9 lines-4.py given three
The width, points.BROAD, was raised from 9 to 14 px after the one fold of line 3h, on that line's own case, and set back to 9 at the review: it had won no line. This gives the counts beside each other. PROBE_BENCH: the scripts of a tree."""
import os
import pathlib
import runpy
import sys
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / 'reviews' / 'probes-near2'))
import base                                                                     # noqa: E402,F401  the guard comes first in there, and the bench that is asked
from bench import points                                                        # noqa: E402
points.BROAD = int(sys.argv[1])
points.narrow.__defaults__ = (points.BROAD,)
print('the second rule asks lights of up to', points.BROAD, 'px')
sys.argv = sys.argv[2:]
sys.path.insert(0, str((HERE / sys.argv[0]).parent))
runpy.run_path(str(HERE / sys.argv[0]), run_name='__main__')
