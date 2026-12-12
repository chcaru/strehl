"""Lane frame-blur: the capture folders measured, as `<tag>\t<folder>` lines for fb_measure.py.

  python specs.py <out.txt> <set> [...]

Sets: beetle, day2, dense, settle, night2, scarab, product. Folders come from the rig lanes' captures.json files
(read only); the beetle's from the brief.
"""
import json
import pathlib
import sys

CAPS = pathlib.Path('C:/strehl-scratch/impl/rig/caps')
N3 = CAPS / 'night3'
BEETLE = [('n1', 'stack-1797077710177-12054'), ('n2', 'stack-1797078314399-12054'),
          ('n3', 'stack-1797078967033-12054'), ('n4', 'stack-1797079348439-12054')]


def rows(path):
    d = json.loads(path.read_text())
    return d['captures'] if isinstance(d, dict) and 'captures' in d else d


def by_tag(path, tags):
    out = []
    for r in rows(path):
        if r.get('tag') in tags:
            out.append((tags[r['tag']], r['folder']))
    return out


SETS = {
    'beetle': lambda: [(t, str(N3 / n)) for t, n in BEETLE],
    'day2': lambda: by_tag(CAPS / 'day2' / 'captures.json', {'D2-b-held': 'held', 'D2-b-furnace': 'furn'}),
    'dense': lambda: by_tag(CAPS / 'day2' / 'captures.json', {'D2-dense': 'dense'}),
    'settle': lambda: by_tag(CAPS / 'day2' / 'captures.json', {'D2-a1-settle': 'a1', 'D2-a2-settle': 'a2'}),
    'night2': lambda: by_tag(CAPS / 'captures.json', {'N-control': 'nctl', 'N-furnace': 'nfurn',
                                                      'N-stack': 'nstack1', 'N-stack-2': 'nstack2'}),
    'scarab': lambda: by_tag(CAPS / 'captures.json', {'B5-today-1s': 'B5', 'B7-c1-3.2s': 'B7'}),
    'product': lambda: [('product', 'C:\\strehl-scratch\\frontier\\caps\\stack-1796903300319-8919')],
}

if __name__ == '__main__':
    out = []
    for s in sys.argv[2:]:
        out += SETS[s]()
    pathlib.Path(sys.argv[1]).write_text(''.join('%s\t%s\n' % (t, f) for t, f in out))
    print(len(out), 'folders')
