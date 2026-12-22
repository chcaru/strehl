"""What the frames show: the light, the glints, the framing, a pass's completeness. Reads captures, writes none.

    python -B look.py picture FRAME OUT.png [WIDTH]        one frame, plainly developed (for the framing)
    python -B look.py light OUT.json FOLDER [FOLDER ...]   level of every four-shot group in fixed regions (session 2's rule)
    python -B look.py glints OUT.json FOLDER [...]         test groups at one position, any shutters: peaks and pins by colour
    python -B look.py pass OUT.json FOLDER [WORKERS]       every plane: groups, focus reached, watts, light, pins in the
                                                           shortest rung; files against receipts

Glints. Per colour (red, the two greens, blue) on the 2 x 2 cells of the active area. A site's value is the largest of its
3 x 3 neighbours of the same colour, then the second largest of the four members, so that a spot one frame alone shows is
not a glint. The peak of an exposure is the largest such value, in parts of full scale (white less black). The glint's level
is read from the longest exposure whose peak is under 0.95, and given in stops over the base's full scale. Pinned: within
2 DN of white, counted per member and averaged. The base must read pinned where the subject has glints: the check that the
measure can fail.
"""
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import rawpy
from scipy.ndimage import maximum_filter

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'qf-rigsessions' / 'session2'))
import analyse  # noqa: E402  (pick_regions, level, over_black: the rule fixed in session 2, unchanged)

ARCHIVE = 'C:/strehl-scratch/impl/qf-javanica/bin/strehl-raw-archive.exe'
TMP = 'C:/strehl-scratch/impl/qf-javanica/tmp'
WHITE = 16383
COLOURS = ('red', 'green1', 'green2', 'blue')


def rows(p):
    return [json.loads(x) for x in pathlib.Path(p).read_text(encoding='utf-8').splitlines() if x.strip()]


def restore(straw, then):
    pathlib.Path(TMP).mkdir(parents=True, exist_ok=True)
    straw, tmp = pathlib.Path(straw), pathlib.Path(tempfile.mkdtemp(prefix='l-', dir=TMP))
    try:
        if straw.suffix == '.straw':
            subprocess.run([ARCHIVE, 'restore', str(straw), '--output-dir', str(tmp)], check=True, capture_output=True)
            arw = tmp / straw.name[:-len('.straw')]
        else:
            arw = straw
        with rawpy.imread(str(arw)) as raw:
            return then(raw)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def decode(straw):
    return restore(straw, lambda raw: (raw.raw_image_visible.copy(), np.array(raw.black_level_per_channel, np.float32),
                                       raw.raw_pattern.copy(), raw.color_desc.decode()))


def planes(img, black, pattern, desc):
    """{colour: (DN over black, full scale over black)} as half-size planes."""
    out, greens = {}, 0
    for y in (0, 1):
        for x in (0, 1):
            c = desc[pattern[y, x]]
            if c == 'G':
                greens += 1
            name = {'R': 'red', 'B': 'blue', 'G': 'green%d' % greens}[c]
            b = black[pattern[y, x]]
            p = img[y::2, x::2]
            h, w = img.shape[0] // 2, img.shape[1] // 2
            out[name] = (p[:h, :w].astype(np.float32) - b, float(WHITE - b))
    return out


def groups(folder):
    """Every four-shot group of a run in the order taken."""
    out = []
    for e in rows(pathlib.Path(folder) / 'events.jsonl'):
        if e['event'] == 'capture_buffered':
            d = e['data']
            code = d['exposure']['shutter']
            out.append({'ordinal': d['ordinal'], 'tier': d.get('tier') or 'base', 'code': code,
                        'seconds': (code >> 16) / (code & 0xffff), 'watts': (d.get('lamp') or {}).get('watts'),
                        'unix': e['unix_ms'] / 1000, 'target': d.get('target'),
                        'files': [str(pathlib.Path(folder) / (f['name'] + '.straw')) for f in d['response']['files']]})
    return out


def picture(frame, out, width=1600):
    from PIL import Image
    rgb = restore(frame, lambda raw: raw.postprocess(use_camera_wb=True, half_size=True, no_auto_bright=False,
                                                     auto_bright_thr=0.002, output_bps=8))
    im = Image.fromarray(rgb)
    im.resize((int(width), round(im.height * int(width) / im.width)), Image.LANCZOS).save(out)
    print(out, im.size, 'to width', width)


def spread(v):
    v = np.array(v, float)
    steps = np.abs(np.diff(v)) / v[:-1] if len(v) > 1 else np.array([0.0])
    return {'neighbour_step_max': round(float(steps.max()), 4), 'range': round(float((v.max() - v.min()) / np.median(v)), 4)}


def light(out, folders):
    regions, gs = None, []
    for folder in folders:
        for g in groups(folder):
            if g['tier'] != 'base':
                continue
            m = []
            for f in g['files']:
                img, black, pattern, _ = decode(f)
                cfa = analyse.over_black(img, black, pattern)
                if regions is None:
                    regions = analyse.pick_regions(img, cfa)
                m.append({k: analyse.level(cfa, img, regions[k]) for k in ('flat', 'bright', 'lit', 'whole')})
            gs.append({k: g[k] for k in ('unix', 'watts', 'seconds')} | {'members': m})
    res = {'groups': gs}
    for k in ('flat', 'bright', 'lit', 'whole'):
        means = [np.mean([x[k] for x in g['members']]) for g in gs]
        frames = [x[k] for g in gs for x in g['members']]
        within = max((max(x[k] for x in g['members']) - min(x[k] for x in g['members'])) /
                     np.mean([x[k] for x in g['members']]) for g in gs)
        res[k] = {'groups': spread(means), 'frames': spread(frames), 'within_group_max': round(float(within), 4)}
    res['watts'] = [g['watts'] for g in gs]
    pathlib.Path(out).write_text(json.dumps(res, indent=1))
    print(json.dumps({k: res[k] for k in ('flat', 'lit', 'whole', 'bright', 'watts')}))


def group_glints(files):
    """{colour: (peak, pinned sites a member, pinned 2 x 2 cells a member)}: see the top."""
    stack, pins, cells = {c: [] for c in COLOURS}, {c: [] for c in COLOURS}, []
    for f in files:
        ps = planes(*decode(f))
        any_pin = None
        for c, (v, full) in ps.items():
            pin = v >= full - 2
            pins[c].append(int(pin.sum()))
            any_pin = pin if any_pin is None else any_pin | pin
            stack[c].append(np.partition(maximum_filter(v, 3).ravel(), -1)[-1] / full if len(files) == 1 else maximum_filter(v, 3) / full)
        cells.append(int(any_pin.sum()))
    peak = {c: (float(s[0]) if len(files) == 1 else float(np.partition(np.stack(s), len(s) - 2, axis=0)[len(s) - 2].max()))
            for c, s in stack.items()}
    return {'peak': peak, 'pinned': {c: float(np.mean(p)) for c, p in pins.items()}, 'cells': float(np.mean(cells))}


def glints(out, folders):
    gs = []
    for folder in folders:
        foci = json.loads((pathlib.Path(folder) / 'manifest.json').read_text())['focus_positions']
        for g in groups(folder):
            gs.append({'focus': foci[g['ordinal']], 'seconds': g['seconds'], 'code': g['code'], **group_glints(g['files'])})
    res = {'groups': gs, 'level': {}}
    for focus in sorted({g['focus'] for g in gs}):
        at = sorted((g for g in gs if g['focus'] == focus), key=lambda g: -g['seconds'])
        base = at[0]['seconds']
        lv = {}
        for c in COLOURS:
            ok = [g for g in at if g['peak'][c] < 0.95]
            lv[c] = None if not ok else {'read_at_s': ok[0]['seconds'], 'peak_there': round(ok[0]['peak'][c], 3),
                                         'stops_over_base': round(float(np.log2(ok[0]['peak'][c] * base / ok[0]['seconds'])), 2),
                                         'longest_s_at_half': ok[0]['seconds'] * 0.5 / ok[0]['peak'][c]}
        res['level'][str(focus)] = {'base_s': base, 'colours': lv}
        for g in at:
            print(focus, '%.5f s' % g['seconds'], 'peak', {c: round(p, 3) for c, p in g['peak'].items()}, 'pinned',
                  {c: round(p) for c, p in g['pinned'].items()}, 'cells', round(g['cells']))
        print(focus, json.dumps(lv))
    pathlib.Path(out).write_text(json.dumps(res, indent=1))


def one_plane(job):
    ordinal, base, rung, regions = job
    img, black, pattern, _ = decode(base[0])
    lit = analyse.level(analyse.over_black(img, black, pattern), img, regions['lit']) if regions else None
    return ordinal, lit, group_glints(rung) if rung else None


def run_pass(out, folder, workers='4'):
    folder = pathlib.Path(folder)
    man, res = (json.loads((folder / n).read_text()) for n in ('manifest.json', 'result.json'))
    foci, ev = man['focus_positions'], rows(folder / 'events.jsonl')
    gs = groups(folder)
    got = {e['data']['ordinal']: e['data']['response']['readback'] for e in ev if e['event'] == 'focus_complete'}
    size = {r['logical_name']: r for r in rows(folder / 'transfer-receipts.jsonl')}
    h = man['plan'].get('highlight')
    rungs = [h[k] for k in ('shutter', 'shorter', 'shortest') if h.get(k)] if h else []
    faults = []
    for o in range(len(foci)):
        mine = [g for g in gs if g['ordinal'] == o]
        codes = [g['code'] for g in mine if g['tier'] != 'base']
        want = rungs if h and o % h['every'] == 0 else []
        if not any(g['tier'] == 'base' for g in mine) or any(c not in codes for c in want):
            faults.append(['plane %d' % (o + 1), 'groups missing', codes])
        if got.get(o) != foci[o]:
            faults.append(['plane %d' % (o + 1), 'focus', foci[o], got.get(o)])
        for g in mine:
            for f in g['files']:
                p = pathlib.Path(f)
                if len(g['files']) != man['pixel_shift_shots'] or not p.exists() or p.stat().st_size == 0 or \
                        p.name[:-len('.straw')] not in size:
                    faults.append([p.name, 'missing, empty or without a receipt'])
    first = next(g for g in gs if g['tier'] == 'base' and g['ordinal'] == len(foci) // 2)
    img, black, pattern, _ = decode(first['files'][0])
    regions = analyse.pick_regions(img, analyse.over_black(img, black, pattern))
    jobs = []
    for o in range(len(foci)):
        base = [g for g in gs if g['ordinal'] == o and g['tier'] == 'base'][-1:]
        rung = sorted((g for g in gs if g['ordinal'] == o and g['tier'] != 'base'), key=lambda g: g['seconds'])[:1]
        if base:
            jobs.append((o, base[0]['files'], rung[0]['files'] if rung else None, regions))
    with ProcessPoolExecutor(int(workers)) as ex:
        done = list(ex.map(one_plane, jobs))
    watts = [g['watts'] for g in gs if g['watts']]
    pinned = [(o, round(r['cells'], 1), {c: round(p, 1) for c, p in r['pinned'].items() if p}) for o, _, r in done if r and r['cells']]
    summary = {'outcome': res['outcome'], 'planes': len(foci), 'groups': len(gs), 'frames': sum(len(g['files']) for g in gs),
               'first_last_focus': [foci[0], foci[-1]], 'faults': faults, 'watts': [min(watts), max(watts)] if watts else None,
               'reactions': sum(e['event'] == 'highlight_reaction' for e in ev),
               'retakes': sum(e['event'].startswith('retake') for e in ev),
               'rung_planes': sum(1 for d in done if d[2]), 'planes_pinned_in_shortest': len(pinned),
               'worst_pinned': sorted(pinned, key=lambda x: -x[1])[:5],
               'gb': round(sum(p.stat().st_size for p in folder.iterdir()) / 1e9, 1),
               'minutes': round((gs[-1]['unix'] - gs[0]['unix']) / 60, 1)}
    pathlib.Path(out).write_text(json.dumps({'summary': summary, 'planes': [
        {'ordinal': o, 'focus': foci[o], 'reached': got.get(o), 'level': lv, 'shortest_rung': r} for o, lv, r in done]}, indent=1))
    print(json.dumps(summary))


if __name__ == '__main__':
    op, a = sys.argv[1], sys.argv[2:]
    {'picture': picture, 'pass': run_pass}.get(op, lambda *x: {'light': light, 'glints': glints}[op](x[0], x[1:]))(*a)
