"""What a card says of harm may not get better by itself: every card of a base against the cards of this tree.

    python harms.py BASE          BASE is a commit, 2e07d6ec9 for this lane

It names a card that is gone, a typed state that changed, a sentence of harm or of doubt that is no longer there word for word, a row
[[ran]] that is gone or changed, and a new row that says more than "tried" or "taken out", for the computed state rises by such rows
alone. It holds shelf/read.txt, byte for byte, against the base in every commit since, and ends with 1 where one is found. --plant takes
the first card that has one without its harms and its last row, in memory, to show that this is seen.
"""
import os, pathlib, subprocess, sys, tomllib
if os.environ.get('MEMGUARD'):
    sys.path.insert(0, os.environ['MEMGUARD']); import memguard; memguard.limit(1)

ROOT = pathlib.Path(__file__).resolve().parents[4]
SENTENCES = ('fails_on', 'unsure', 'state')


def git(*a):
    return subprocess.run(['git', '-C', str(ROOT), *a], capture_output=True, check=True).stdout


def sentences(card):
    """Every sentence of harm that somebody typed, each by itself."""
    out = set()
    for k in SENTENCES:
        v = card.get(k)
        out |= {(k, str(x)) for x in (v if isinstance(v, list) else [v])} if v else set()
    return out


def main(base, *more):
    said = []
    cards = [f for f in git('ls-tree', '-r', '--name-only', base, 'shelf').decode().splitlines() if f.endswith('/card.toml')]
    for f in cards:
        was, now = tomllib.loads(git('show', f'{base}:{f}').decode('utf-8')), ROOT / f
        name = f.split('/')[1]
        if not now.is_file():
            said.append(f'{name}: the card is gone')
            continue
        now = tomllib.loads(now.read_text('utf-8'))
        if '--plant' in more and sentences(was) and was.get('ran') and not said:
            now = {k: v for k, v in now.items() if k not in SENTENCES} | {'ran': [r for r in now['ran'] if r != was['ran'][-1]]}
        said += [f'{name}: {k} no longer says {v!r}' for k, v in sorted(sentences(was) - sentences(now))]
        rows = now.get('ran', [])
        said += [f"{name}: the row of {r.get('subject')} is gone or changed" for r in was.get('ran', []) if r not in rows]
        said += [f"{name}: a new row says {r.get('result')!r}" for r in rows
                 if r not in was.get('ran', []) and r.get('result') not in ('tried', 'taken out')]
    changed = git('rev-list', f'{base}..HEAD', '--', 'shelf/read.txt').decode().split()
    said += [f'{c[:9]} changes shelf/read.txt' for c in changed]
    if (ROOT / 'shelf/read.txt').read_bytes().replace(b'\r\n', b'\n') != git('show', f'{base}:shelf/read.txt').replace(b'\r\n', b'\n'):
        said.append('shelf/read.txt is not the base\'s')
    print('\n'.join(said) or f'{len(cards)} cards: every harm, doubt, state and row of {base} stands, and read.txt is its own in every commit')
    sys.exit(bool(said))


if __name__ == '__main__':
    main(*sys.argv[1:])
