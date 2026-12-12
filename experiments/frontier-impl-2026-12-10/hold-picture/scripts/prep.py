"""Lane hold-picture: isolated input copies of the two stacks, and their odd and even halves.

  python prep.py snapshot <out.txt>     every file of both capture folders: name, size, mtime (before and after)
  python prep.py copy                   copy each capture folder into in/<tag>/ (the capture is only read)
  python prep.py halves                 in/<tag>-odd/ and in/<tag>-even/: hard links to this lane's own copies of
                                        the planes' RAWs, and an events.jsonl with only those planes' events

Halves: "odd" keeps planes 1, 3, ..., 19 (ordinals 0, 2, ...), "even" planes 2, 4, ..., 20. Events that carry an
ordinal (focus_intent, focus_complete, capture_intent, capture_buffered, error_correction_off) are kept for the half's
planes only; every other event is kept. The manifest's focus_positions list is cut to the half's positions. Plane
numbers and file names are left as recorded. result.json and transfer-receipts.jsonl are copied whole.
"""
import json
import os
import pathlib
import shutil
import sys

CAPS = pathlib.Path('C:/strehl-scratch/impl/rig/caps/day2')
SCR = pathlib.Path('C:/strehl-scratch/impl/hold-picture')
STACKS = {'H': 'stack-1797021511920-643', 'F': 'stack-1797021674712-643'}


def snapshot(out):
    rows = []
    for tag, name in STACKS.items():
        d = CAPS / name
        for p in sorted(d.iterdir()):
            st = p.stat()
            rows.append('%s\t%s\t%d\t%d' % (name, p.name, st.st_size, st.st_mtime_ns))
    pathlib.Path(out).write_text('\n'.join(rows) + '\n')
    print(len(rows), 'files')


def copy():
    for tag, name in STACKS.items():
        dst = SCR / 'in' / tag
        if dst.exists():
            print('exists', dst)
            continue
        tmp = SCR / 'in' / (tag + '.part')
        shutil.copytree(CAPS / name, tmp)
        os.replace(tmp, dst)
        print('copied', name, '->', dst)


def halves():
    for tag in STACKS:
        src = SCR / 'in' / tag
        ev = [json.loads(l) for l in open(src / 'events.jsonl', encoding='utf-8') if l.strip()]
        man = json.loads((src / 'manifest.json').read_text(encoding='utf-8'))
        for half, parity in (('odd', 0), ('even', 1)):
            dst = SCR / 'in' / ('%s-%s' % (tag, half))
            if dst.exists():
                shutil.rmtree(dst)
            dst.mkdir()
            keep, files = [], []
            for e in ev:
                o = e.get('data', {}).get('ordinal') if isinstance(e.get('data'), dict) else None
                if o is not None and e['event'] in ('focus_intent', 'focus_complete', 'capture_intent',
                                                    'capture_buffered', 'error_correction_off'):
                    if o % 2 != parity:
                        continue
                    if e['event'] == 'capture_buffered':
                        files += [f['name'] for f in e['data']['response']['files']]
                keep.append(e)
            with open(dst / 'events.jsonl', 'w', encoding='utf-8', newline='\n') as f:
                for e in keep:
                    f.write(json.dumps(e, separators=(',', ':')) + '\n')
            m = dict(man)
            m['focus_positions'] = [p for i, p in enumerate(man['focus_positions']) if i % 2 == parity]
            (dst / 'manifest.json').write_text(json.dumps(m, indent=2), encoding='utf-8')
            # the receipts bind each RAW's name to its SHA-256; the engine counts a group only when its files are
            # durable by them (entries for the other half's files are unused)
            for n in ('result.json', 'transfer-receipts.jsonl'):
                shutil.copy2(src / n, dst / n)
            for n in files:
                os.link(src / (n + '.straw'), dst / (n + '.straw'))
            print(dst, len(files), 'RAWs', m['focus_positions'])


if __name__ == '__main__':
    {'snapshot': lambda: snapshot(sys.argv[2]), 'copy': copy, 'halves': halves}[sys.argv[1]]()
