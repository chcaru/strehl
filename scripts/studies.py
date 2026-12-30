"""The studies from the command line: found, read, opened on another photograph, and held to their form.

    python scripts/studies.py                                       all of them, a line each
    python scripts/studies.py "a beetle as a night sky"             the nearest
    python scripts/studies.py star-chart                            the card of one
    python scripts/studies.py star-chart --master FILE --out FOLDER opened on a photograph, or what that photograph lacks
    python scripts/studies.py --view                                one page over all that was made and all kinds, to open from disk
    python scripts/studies.py --again FOLDER OUT                    a kept study made once more, from its own folder
    python scripts/studies.py --check                               are they all sound?
    python scripts/studies.py --check FOLDER ...                    the same for studies that stand elsewhere
    python scripts/studies.py --ran NAME FOLDER "green scarab"      a run that somebody has looked at becomes a row of its card
    python scripts/studies.py --write                               the table of studies/README.md, out of the cards
    python scripts/studies.py --own NAME                            who wrote it for this house signs its present text
    python scripts/studies.py --trust FOLDER "what they said"       your person trusts the author of this one

Files are named as the card names them (--master, --depth, --planes, --crossed, --places, ...), numbers as the study's README does.
It ends with 0 when all went well, with 3 when the photograph lacks something, with 4 when this PC has too little memory just now,
with 1 when it was refused or is not sound.
"""
import importlib
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
importlib.import_module('bench')
S = sys.modules['bench.studies']


def named(words):
    """--name value value ..., or --name=value, as {name: value or a list}."""
    given, last = {}, None
    for w in words:
        if w.startswith('--'):
            last, equals, value = w[2:].partition('=')
            last = last.replace('-', '_')
            given[last] = [value] if equals else []
        elif last is None:
            raise S.Refused(f'{w!r}: a file is named by its word, as --master FILE')
        else:
            given[last].append(w)
    for k, v in given.items():
        if not v:
            raise S.Refused(f"--{k.replace('_', '-')} names nothing")
    return {k: v if len(v) > 1 else v[0] for k, v in given.items()}


def main(words):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    if words[:1] == ['--check']:
        wrong = S.check(words[1:] or None)
        print('\n'.join(wrong) or 'the studies are sound')
        return 1 if wrong else 0
    if words == ['--view']:
        S.studies(view=True)
    elif words[:1] == ['--again'] and len(words) == 3:
        print(S.beside.again(*words[1:]))
    elif words[:1] == ['--own'] and len(words) == 2:
        print(S.sign_own(words[1]))
    elif words == ['--write']:
        print(S.write())
    elif words[:1] == ['--ran'] and len(words) in (4, 6):               # NAME FOLDER SUBJECT [RESULT WHY]
        print(S.ran(*words[1:]))
    elif words[:1] == ['--trust'] and len(words) == 3:
        print(S.trust(*words[1:]))
    elif words[:1] and words[0].startswith('-'):
        print(__doc__)
        return 0 if words[0] in ('-h', '--help') else 2
    elif len(words) > 1 and words[1:] not in (['--help'], ['-h']):
        got = S.studies(words[0], **named(words[1:]))
        return 0 if got else S.LATER if got.later else S.LACKS
    else:
        S.studies(*words[:1])
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main(sys.argv[1:]))
    except (S.Refused, S.closed.Closed) as why:
        sys.exit(str(why))
