"""The shelf from the command line: the same page and the same lines as `shelf()` in Python.

    python scripts/shelf.py                             the page
    python scripts/shelf.py "mirrors turn pale"         the nearest
    python scripts/shelf.py --run NAME START OUT        a tool from its card alone: before, after and a record in the new folder OUT. START
                                                        is the folder of a kept window, a picture, or made. What it asks for follows
                                                        as name=value, a list as places="[(100, 200)]"; at="(x, y)" and size=600 take a
                                                        part. --anyway runs a tool that is refused for everybody
    python scripts/shelf.py --see START OUT.png         a start as it is, with a line each 100 px, to read places off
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
import os
import pathlib
import subprocess
import sys

if __name__ == '__main__' and '--run' in sys.argv[1:2] and not sys.flags.isolated:      # no file of the folder that it is called from,
    sys.exit(subprocess.run([sys.executable, '-I', '-B', '-X', 'utf8', os.path.abspath(__file__), *sys.argv[1:]]).returncode)    # and no PYTHONPATH

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
S = importlib.import_module('bench.shelf')
C = importlib.import_module('bench.cardrun')


def run(name, start, out, given):
    sys.path.remove(str(pathlib.Path(__file__).resolve().parent))          # the bench is loaded: from here a program finds it and the packages
    anyway = '--anyway' in given
    note = S.use(name).on(start, out, anyway=anyway, **C.words(g for g in given if g != '--anyway'))
    print(f"{note['ending']}: {note['did'] or 'it changed nothing, and tells this'}")
    for k, v in note['told'].items():
        print(f'    {k}: {v}')
    print(f"{out}: picture.png, before, after and record.json. {note['start']}, its colours by {note['colours']}")


def main(words):
    sys.stdout.reconfigure(encoding='utf-8')
    if words[:1] == ['--write']:
        S.write()
    elif words[:1] == ['--switches'] and len(words) == 2:
        S._save(S.ROOT / 'shelf/switches.toml', S._text(words[1]))
        S.write()
    elif words[:1] == ['--run'] and len(words) > 3:
        run(*words[1:4], words[4:])
    elif words[:1] == ['--see'] and len(words) > 2:
        file, s = C.see(*words[1:3], **C.words(words[3:]))
        print(f'{s.said}, {s.light.shape[1]} x {s.light.shape[0]} px, middle at {s.at}: {file}')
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
    except (S.Refused, C.Cannot, C.closed.Closed) as why:
        sys.exit(str(why))
