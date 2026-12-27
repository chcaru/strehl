"""The finishes from the command line, for whoever keeps them. To make one again: `remake` of the bench.

    python scripts/finishes.py                                  which there are
    python scripts/finishes.py green-scarab-a2                  the card of one
    python scripts/finishes.py --check                          are they all sound?
    python scripts/finishes.py --note NAME MASTER               the lines that say what a merge owes, out of the run.json beside it
    python scripts/finishes.py --keep NAME MASTER OUT.tif CHOSEN.tif CHOSEN.jpg
                                                                writes chosen/ anew, where OUT comes out as CHOSEN, every pixel

Making one again: from bench import *; remake('green-scarab-a2', on=stack('PATH OF THE MERGE'), out='again.tif')
"""
import importlib
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
bench = importlib.import_module('bench')
R = sys.modules['bench.remake']


def main(words):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    if words == ['--check']:
        wrong = R.check()
        print('\n'.join(wrong) or 'the finishes are sound')
        return 1 if wrong else 0
    if words[:1] == ['--note'] and len(words) == 3:
        R.Finish(words[1])
        print(R.note_of(words[2]))
    elif words[:1] == ['--keep'] and len(words) >= 4:
        print(R.keep(words[1], bench.stack(words[2]), words[3], words[4:]))
    elif words[:1] and words[0].startswith('-'):
        print(__doc__)
        return 0 if words[0] in ('-h', '--help') else 2
    else:
        bench.remake(*words[:1])
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main(sys.argv[1:]))
    except (R.Refused, R.closed.Closed) as why:
        sys.exit(str(why))
