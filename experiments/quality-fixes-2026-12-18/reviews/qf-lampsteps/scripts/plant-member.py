"""qf-review-lampsteps, question e: a member step the assembly's one gain per member cannot divide out.

    python -I plant-member.py <group capture> <out dir> <member> <g_R> <g_G> <g_G2> <g_B>

Copies a one-group capture (session 2), rewriting member <member>'s frame with a gain per CFA site (site =
2 * (y % 2) + x % 2 of the active area: 0 R, 1 G, 2 G2, 3 B, as the lane's gains files) by the lane's own
route (equalise.one, this review's copy of equalise.py: restore, scale over black, keep photosites at or over
0.95 of the range, verify the decode, pack). The other members are written through the same route at gain 1
(byte-identical). events.jsonl's SHA-256 for rewritten files is updated; a missing transfer-receipts.jsonl is
left missing. Arms used: all sites x 1.10 (a pure light step; the engine must divide it out) and blue alone
x 1.10 (a colour step: one luma gain removes about a tenth of it, the rest must show as weave).
"""
import json
import pathlib
import shutil
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import equalise  # noqa: E402


def main():
    cap, out, member = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), int(sys.argv[3])
    g = [float(x) for x in sys.argv[4:8]]
    assert not out.exists()
    out.mkdir(parents=True)
    pathlib.Path(equalise.TMP).mkdir(parents=True, exist_ok=True)
    res = {}
    for p in sorted(cap.iterdir()):
        if not p.name.endswith('.straw'):
            shutil.copyfile(p, out / p.name)
            continue
        k = int(p.name.split('-')[1].split('.')[0])
        gain = g if k == member else [1.0] * 4
        r = equalise.one((str(p), str(out / p.name), gain))
        res[p.name] = r
        print(p.name, 'gain', gain, 'kept', r['kept'], 'changed', r['changed'])
    lines = []
    for line in open(cap / 'events.jsonl', encoding='utf-8'):
        e = json.loads(line)
        for f in (((e.get('data') or {}).get('response') or {}).get('files')) or []:
            if f.get('name') in res:
                f['sha256'] = res[f['name']]['sha256']
        lines.append(json.dumps(e, separators=(',', ':')))
    (out / 'events.jsonl').write_text('\n'.join(lines) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
