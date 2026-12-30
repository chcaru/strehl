"""Runs each card on its start of places.toml, by the command alone, and works out from the files whether the fault fell.

    python places.py TREE STARTS.toml OUT [tool ...] [--again]

TREE is the checkout or the signed copy whose scripts/shelf.py runs. STARTS.toml says where each start lies on this PC (S = "a folder")
and stays out of the repository. OUT is a folder of one's own: a folder for each run, and results.json. --again runs each a second time
and holds the bytes of the two against each other. This program imports no tool and nothing of the bench: a number is its own.
"""
import json, os, pathlib, subprocess, sys, tomllib
if os.environ.get('MEMGUARD'):
    sys.path.insert(0, os.environ['MEMGUARD']); import memguard; memguard.limit(2.5)
import cv2
import numpy as np

HERE = pathlib.Path(__file__).resolve().parents[1]


def disc(a, x, y, r):
    """(The px of a disc, the px of a ring round it from 2 r + 4 to 2 r + 12), a row each."""
    v, u = np.indices(a.shape[:2], np.float32)
    d = np.hypot(u - x, v - y)
    return a[d <= r], a[(d >= 2 * r + 4) & (d <= 2 * r + 12)]


def box(a, b):
    return a[b[1]:b[3], b[0]:b[2]]


def off(a, at):
    share = lambda p: np.median(p, 0) / max(float(np.median(p, 0).sum()), 1e-6)
    inside, ring = disc(a, *at)
    return float(np.abs(share(inside) - share(ring)).sum())


def over(a, at):
    inside, ring = disc(a, *at)
    return abs(float(inside.mean() / max(np.median(ring), 1e-6)) - 1)


def fine(a, b):
    v = np.maximum(a.mean(-1), 0).astype(np.float32)
    drawing = cv2.GaussianBlur(v, (0, 0), .8) - cv2.GaussianBlur(v, (0, 0), 3)
    return float(box(drawing, b).std() / max(box(v, b).mean(), 1e-6))


NUMBER = {'off': off, 'over': over, 'fine': fine, 'mean': lambda a, b: float(box(a, b).mean()),
          'pair': lambda a, b: abs(float(np.log2(box(a, b[0]).mean() / box(a, b[1]).mean()))),
          'white': lambda a, _: float((a > 1).any(-1).mean())}


def moved(a, b, some):
    """The boxes that changed by more than they may."""
    out = []
    for where, most in some:
        x, y = box(a, where), box(b, where)
        got = 0. if np.array_equal(x, y) else abs(float(y.mean() / max(x.mean(), 1e-9)) - 1) if most else 1.
        if got > most:
            out.append(f'{where} by {got:.3f}, {most} allowed')
    return out


def held(r, folder, against):
    """(Whether the run did what places.toml asks, the numbers in words, what else is wrong)."""
    note = json.loads((folder / 'record.json').read_text('utf-8'))
    a = np.load(folder / 'before.npy')
    b = np.load(folder / 'after.npy') if (folder / 'after.npy').is_file() else None
    told, at, kind, wrong = note['told'], r['at'], r['number'], []
    if b is not None:
        wrong += moved(a, b, r.get('stays', []))
        if a.shape == b.shape and int((a.astype(float) != b).any(-1).sum()) != note['numbers']['px moved']:
            wrong.append('the record counts other px than the files hold')
    if not all(np.isfinite(x).all() for x in (a, b) if x is not None):
        wrong.append('a px that is no number')
    if 'keeps_fine' in r:
        where, least = r['keeps_fine']
        got = fine(b, where) / fine(a, where)
        wrong += [f'fine drawing at {where} fell to {got:.2f}, {least} asked'] if got < least else []
    if kind in NUMBER:
        x, y = NUMBER[kind](a, at), NUMBER[kind](b, at)
        good = y >= x * r['rises'] if 'rises' in r else y <= x * (1 - r['falls']) and x > 0
        return good, f'{kind} {x:.4g} -> {y:.4g}', wrong
    if kind == 'told' and against:
        x, y = told[at], json.loads((against / 'record.json').read_text('utf-8'))['told'][at]
        return y <= x * (1 - r['falls']), f'{at} {x} -> {y} blurred', wrong
    if kind == 'told':
        v = told[at] if not isinstance(told[at], list) else len(told[at])
        return r['between'][0] <= v <= r['between'][1], f'{at}: {v}', wrong
    if kind == 'covers':
        thing, mask = a.max(-1) > 0, np.load(folder / 'mask.npy') > .5
        share, ground = float((mask & thing).sum() / thing.sum()), float((mask & ~thing).sum() / max((~thing).sum(), 1))
        return share >= r['between'][0] and ground <= r['ground_taken'], f'covers {share:.3f}, takes {ground:.4f} of the ground', wrong
    if kind == 'mask':
        m = np.load(folder / 'mask.npy')
        x, y = (float((box(m, w) > .5).mean()) for w in at)
        return x >= r['between'][0] and y <= r['between'][1], f'takes {x:.2f} of its like and {y:.2f} of the other', wrong
    if kind == 'in box':
        n = len(set(np.unique(box(np.load(folder / 'which.npy'), at)).tolist()) - {0.0, -1.0})
        return r['between'][0] <= n <= r['between'][1], f'{n} in the box', wrong
    if kind == 'enlarged':
        x, y, u, v, k = at
        was = cv2.resize(a[y - 6:y + 7, x - 6:x + 7], None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC).mean(-1).ravel()
        n = 13 * k // 2
        now = b[v - n:v + n + 1, u - n:u + n + 1].mean(-1).ravel()[:was.size]
        like = float(np.corrcoef(was, now)[0, 1])
        return like > .95, f'the enlargement is like its place by {like:.3f}', wrong
    if kind == 'drawn':
        marks = np.load(folder / 'marks.npy')
        off_marks = np.array_equal(a[marks == 0], b[marks == 0])
        return bool(off_marks and marks.any()), f'{int((marks > 0).sum())} px drawn, every other px {"as it was" if off_marks else "CHANGED"}', wrong
    if kind == 'lighter':
        up, down = float((b.mean(-1) > a.mean(-1) * 1.2 + 1e-6).mean()), float((b.mean(-1) < a.mean(-1) * .98 - 1e-6).mean())
        return bool(up > .02 and down < .001), f'{up:.3f} of the px lighter, {down:.4f} darker', wrong
    if kind in ('fold', 'finish'):
        return None, f'{note["numbers"].get("px moved")} px moved; held against the bench\'s own {kind} by checks/lines.py', wrong
    return None, 'by eye' if kind == 'eye' else 'nothing asked but what stays', wrong


def main(tree, starts, out, *tools):
    again, tools = '--again' in tools, [t for t in tools if t != '--again']
    starts, out = tomllib.loads(pathlib.Path(starts).read_text('utf-8')), pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)
    file = out / 'results.json'
    done = json.loads(file.read_text('utf-8')) if file.is_file() else {}

    def go(name, r, start, more=()):
        """One run by the command. Gives (its folder or None, what it said)."""
        given = ['='.join((g.partition('=')[0], starts.get(g.partition('=')[2], g.partition('=')[2]))) for g in r.get('given', [])]
        whole = ['size=whole'] if r['start'][0] in 'WM' else []
        cmd = [sys.executable, str(pathlib.Path(tree) / 'scripts' / 'shelf.py'), '--run', r['tool'], start, str(out / name), *given, *whole, *more]
        p = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
        return (out / name if p.returncode == 0 and (out / name / 'record.json').is_file() else None), (p.stdout + p.stderr)[-600:]

    for r in tomllib.loads((HERE / 'places.toml').read_text('utf-8'))['run']:
        if tools and r['tool'] not in tools:
            continue
        name = f"{r['tool']}-{r['start'].replace('#', '-numbers')}"
        if any(pathlib.Path(os.environ.get('QUIET') or HERE).glob('*.flag')):
            sys.exit('a quiet flag stands: stopped before ' + name)
        if name in done:
            continue
        folder, said = go(name, r, starts[r['start']])
        if folder is None:
            row = {'ending': 'could not', 'said': said}
        else:
            against = None
            if r.get('against') == 'blurred' and r['tool'] != 'referee':          # its control is referee.py: a file of a run is in other colours
                np.save(out / f'{name}-blurred.npy', cv2.GaussianBlur(np.load(folder / 'before.npy'), (0, 0), 2))
                against, said = go(name + '-second', r, str(out / f'{name}-blurred.npy'))
            ending = json.loads((folder / 'record.json').read_text('utf-8'))['ending']
            if r['tool'] == 'referee':
                good, words, wrong = None, 'its control is checks/referee.py', []
            elif r.get('against') and against is None:
                good, words, wrong = False, 'the second asking could not: ' + said, []
            else:
                good, words, wrong = held(r, folder, against)
            row = {'ending': ending, 'did what was asked': good if good is None else bool(good), 'number': words, 'wrong': wrong}
            if again:
                twice, _ = go(name + '-twice', r, starts[r['start']])
                row['same bytes twice'] = twice is not None and all(f.read_bytes() == (twice / f.name).read_bytes() for f in folder.glob('*.npy'))
        done[name] = row
        file.write_text(json.dumps(done, indent=1, ensure_ascii=False), 'utf-8')
        print(name, '|', '; '.join(f'{k}: {v}' for k, v in row.items() if v not in ([], None)), flush=True)


if __name__ == '__main__':
    main(*sys.argv[1:])
