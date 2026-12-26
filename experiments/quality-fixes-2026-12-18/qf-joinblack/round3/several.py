"""Several of these scripts one after the other in one hold of the card's lock, in this thread.
    python -B several.py <script.py arg arg ...> [<script.py ...> ...]        each in one argument"""
import runpy
import shlex
import traceback

from fin import *

HERE_ = HERE.parent
with render.held('round3', 14):
    for line in sys.argv[1:]:
        sys.argv = shlex.split(line)
        sys.argv[0] = str(HERE_ / sys.argv[0])
        try:
            runpy.run_path(sys.argv[0], run_name='__main__')
            print('done:', line, flush=True)
        except Exception:
            traceback.print_exc()
            print('FAILED:', line, flush=True)
