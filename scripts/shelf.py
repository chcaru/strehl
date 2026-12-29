"""The shelf from the command line: the same page and the same lines as `shelf()` in Python.

    python scripts/shelf.py                             the page
    python scripts/shelf.py "mirrors turn pale"         the nearest
    python scripts/shelf.py --write                     the index and the page again, from the cards
    python scripts/shelf.py --check                     on main: are the cards sound, and are the index and page theirs?
    python scripts/shelf.py --check-cards               on a contribution, which carries cards and no index
    python scripts/shelf.py --switches FILE             a fresh copy of the engine's register, then --write
    python scripts/shelf.py --read soft-floor "a name"  signs one tool: this person or agent, not its author, has read all of its
                                                        present text. It runs from then on, until its text changes
    python scripts/shelf.py --signed origin/main        the rows of read.txt that are new since then, each with its commit: one that
                                                        changes a program or a card as well is no reader's own
"""
import importlib
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
S = importlib.import_module('bench.shelf')


def main(words):
    sys.stdout.reconfigure(encoding='utf-8')
    if words[:1] == ['--write']:
        S.write()
    elif words[:1] == ['--switches'] and len(words) == 2:
        S._save(S.ROOT / 'shelf/switches.toml', S._text(words[1]))
        S.write()
    elif words[:1] == ['--read'] and len(words) == 3:
        print(S.sign(*words[1:]))
    elif words[:1] == ['--signed'] and len(words) == 2:
        rows = S.signed_since(words[1])
        for row, commit, wrong in rows:
            print(f'{row} | {commit}' + (f' | NO READER\'S OWN: {wrong}' if wrong else ''))
        print(f'{len(rows)} new, {sum(bool(w) for *_, w in rows)} of them not in a commit of its reader\'s own')
        return 1 if any(w for *_, w in rows) else 0
    elif words[:1] in (['--check'], ['--check-cards']):
        wrong = S.check(cards_only=words[0] == '--check-cards')
        print('\n'.join(wrong) or 'the shelf is sound')
        return 1 if wrong else 0
    elif words[:1] and words[0].startswith('-'):
        print(__doc__)
        return 0 if words[0] in ('-h', '--help') else 2
    else:
        S.shelf(' '.join(words) if words else None)
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main(sys.argv[1:]))
    except S.Refused as why:
        sys.exit(str(why))
