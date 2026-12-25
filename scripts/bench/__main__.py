"""`python scripts/bench`: the help from a bare shell. Every call on one screen; with words after it, a page,
a search, the tour, the guards; `run fold` runs an example."""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:] = [str(HERE.parent)] + [p for p in sys.path if pathlib.Path(p or '.').resolve() != HERE]

import bench                                                                    # noqa: E402

words = sys.argv[1:]
run = len(words) == 2 and words[0] == 'run' and words[1] in bench.__all__
bench.help(words[1] if run else ' '.join(words) or None, run=run)
