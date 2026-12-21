"""Review qf-smallfixes, Q63: a small scratch capture made of the first planes of a real capture.

    python -I subset.py <capture> <out folder> <plane> [<plane> ...]

Copies (reads only) the selected planes' archives, manifest.json, result.json, the journal's events with
every capture event of the other planes dropped, and the receipts of the copied files. The source capture is
never written; the output folder must not exist and must lie under this review's scratch.
"""
import json
import os
import pathlib
import shutil
import sys

SCRATCH = pathlib.Path('C:/strehl-scratch/impl/qf-review-smallfixes').resolve()


def main():
    cap, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]).resolve()
    planes = {int(p) for p in sys.argv[3:]}
    if not str(out).lower().startswith(str(SCRATCH).lower() + os.sep):
        raise SystemExit('REFUSED: output outside the scratch')
    if out.exists():
        raise SystemExit('REFUSED: output exists')
    out.mkdir(parents=True)
    keep_names = set()
    lines = []
    for line in open(cap / 'events.jsonl', encoding='utf-8'):
        e = json.loads(line)
        if e['event'] in ('capture_buffered', 'capture_complete'):
            files = e['data']['response'].get('files') or []
            ps = {f.get('plane') for f in files}
            if not ps & planes:
                continue
            keep_names |= {f['name'] for f in files if f.get('plane') in planes}
        lines.append(line if line.endswith('\n') else line + '\n')
    (out / 'events.jsonl').write_text(''.join(lines), encoding='utf-8')
    rec = []
    for line in open(cap / 'transfer-receipts.jsonl', encoding='utf-8'):
        r = json.loads(line)
        if r.get('logical_name') in keep_names:
            rec.append(line if line.endswith('\n') else line + '\n')
    (out / 'transfer-receipts.jsonl').write_text(''.join(rec), encoding='utf-8')
    for name in ('manifest.json', 'result.json'):
        if (cap / name).exists():
            shutil.copyfile(cap / name, out / name)
    for name in sorted(keep_names):
        shutil.copyfile(cap / (name + '.straw'), out / (name + '.straw'))
    print('planes', sorted(planes), 'files', len(keep_names), 'receipts', len(rec))


if __name__ == '__main__':
    main()
