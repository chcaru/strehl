"""What a lane that brings a new call asks of the search, before it hands back.

    python scripts/asked.py taken [--tree FOLDER] [--against COMMIT or FOLDER]
    python scripts/asked.py gathered STORE ...

`taken` says which kept question your new ways of asking take from another call, and which line did it. It ends with 1 when one is lost,
with 0 when none is, and with 2 when it could not look. `gathered` prints the questions that people asked the bench, from the folders that
BENCH_STORE named for them. Their pages: python scripts/bench taken, python scripts/bench gathered. No program, no card, no photograph.
"""
import importlib
import os
import pathlib
import sys

os.environ.setdefault('OPENBLAS_NUM_THREADS', '4')
os.environ.setdefault('OMP_NUM_THREADS', '4')
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))


def main():
    what = sys.argv[1:2]
    if what not in (['taken'], ['gathered']):
        print(__doc__, file=sys.stderr)
        return 2
    for out in (sys.stdout, sys.stderr):
        out.reconfigure(encoding='utf-8')
    return importlib.import_module(f'bench.{what[0]}').main(sys.argv[2:])


if __name__ == '__main__':
    sys.exit(main())
