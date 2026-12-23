"""The proofs, one phase per call (each holds the lock once per photograph or desktop):
  copies   the three runs' photograph, edits and records into runs/ (checked by SHA-256)
  same     no plate: this build's command line against candidate 24's, HDR and Web, whole files
  place    the desktop: place_plate on each photograph; its frame against the trial's
  plates   the trial's own geometry with set_plate in the desktop, exported there and by the command line; byte equal?
  edge     requirement 1: the same frame ending at the photograph's edge and extended, per step
  old      rule 56: candidate 24 opens, edits and saves a photograph with a plate beside it
"""
import json
import shutil
import sys

from common import *  # noqa: F403

NAMES = list(RUN)
UI, CLI = REL / 'strehl-ui.exe', REL / 'strehl.exe'
PRE = ['--export-presets', SETTINGS / 'export-presets.json', '--preset']
KEEP = ('master.tiff', 'result.tiff', 'result.strehl-edits.json', 'region-recipe.json', 'render.log', 'evidence.strehl', 'live.strehl',
        'result.four-shot-groups.json', 'result.partial.depth.json', 'result.partial.depth.tif', 'highlight-report.jsonl')
out = json.loads((W / 'result.json').read_text()) if (W / 'result.json').exists() else {}


def keep(key, value):
    out[key] = value
    (W / 'result.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
    say(key, json.dumps(value)[:1500])


def copies(tag):
    """A folder of runs to edit: the masters hard to copy are shared by nobody, so each tag has its own edits only."""
    d = W / ('runs-' + tag)
    for r in RUN.values():
        (d / r).mkdir(parents=True, exist_ok=True)
        for n in KEEP:
            src = LIB / r / n
            if src.exists() and not (d / r / n).exists():
                shutil.copyfile(src, d / r / n)
                assert sha(src) == sha(d / r / n), n
    return d


phase = sys.argv[1]
shutil.rmtree(W / 'desk', ignore_errors=True)
names = sys.argv[2:] or NAMES
if phase == 'copies':
    keep('copies', str(copies('a')))
    keep('programs', {'ui': sha(UI), 'cli': sha(CLI), 'c24-ui': sha(C24 / 'Strehl.exe'), 'c24-cli': sha(C24 / 'strehl-cli.exe')})
elif phase == 'same':
    for n in names:
        run = W / 'runs-a' / RUN[n]
        res = {}
        with held('same-' + n):
            for preset in ('HDR', 'Web'):
                a = [run / 'master.tiff', '--recipe', TRIAL / 'recipes' / (n + '.orig.json'), '--without-side-files', *PRE, preset,
                     '--artist', 'x', '--copyright', 'x', '--date-time', '2026-01-01T00:00:00']
                x = develop(CLI, a, W / 'same' / ('%s-%s-new.avif' % (n, preset)))
                y = develop(C24 / 'strehl-cli.exe', a, W / 'same' / ('%s-%s-c24.avif' % (n, preset)))
                res[preset] = {'equal': sha(x) == sha(y), 'bytes': x.stat().st_size, 'sha256': sha(x)}
        keep('same ' + n, res)
elif phase == 'place':
    with held('place'):
        with Desk('place', UI, W / 'runs-a', W / 'exports-place') as d:
            for n in names:
                d.open(n)
                res = {}
                for other in (False, True):
                    for _ in range(60):
                        rc, o = d.call({'operation': 'place_plate', 'other_end': other, 'fill': 0.84, 'aspect': '2:3'}, ok=False)
                        if rc == 0:
                            break
                        if 'being read' not in o:
                            raise RuntimeError(o)
                        time.sleep(1)
                    _, s = d.snap()
                    res['other' if other else 'first'] = s['plate']
                keep('place ' + n, {'trial': geometry(n), **res})
                d.call({'operation': 'undo'})
                d.call({'operation': 'undo'})
elif phase == 'plates':
    for n in names:
        with held('plates-' + n):
            exports = W / 'exports' / n
            shutil.rmtree(exports, ignore_errors=True)
            with Desk('plates-' + n, UI, W / 'runs-a', exports) as d:
                d.open(n)
                d.call({'operation': 'set_plate', 'frame': geometry(n)})
                d.wait(lambda s: s.get('photo_ready'), label='developed')
                st = d.export_ticked()
                time.sleep(2)
            res = {'station': {k: st.get(k) for k in ('result', 'error')}}
            run = W / 'runs-a' / RUN[n]
            for desk in sorted(exports.glob('*.avif')):
                preset = desk.stem.rsplit('-', 1)[1]
                cli = develop(CLI, [run / 'master.tiff', '--recipe', run / 'result.strehl-edits.json', '--side-files', *PRE, preset,
                                    '--artist', WORDS['artist'], '--copyright', WORDS['copyright'], '--date-time', modify_date(desk),
                                    '--seed-ground-key'], W / 'plates' / ('%s-%s-cli.avif' % (n, preset)))
                res[preset] = {'desktop': desk.name, 'bytes': desk.stat().st_size, 'equal': sha(desk) == sha(cli)}
            tif = develop(CLI, [run / 'master.tiff', '--recipe', run / 'result.strehl-edits.json', '--side-files', *PRE, 'Print'],
                          W / 'plates' / (n + '-16bit.tif'))
            res['16bit'] = tif.name
        keep('plates ' + n, res)
elif phase == 'edge':
    n = 'green-scarab'
    run = W / 'runs-a' / RUN[n]
    base = json.loads((run / 'result.strehl-edits.json').read_text(encoding='utf-8'))
    # Output size (w, h) by the picture's turn; the photograph lies across, so the stored sides are (h, w).
    arms = {-90.0: {'edge': (6336, 9504), 'wide': (6336 + 1200, 9504 + 1800)},
            -89.0: {'edge': (5700, 8550), 'wide': (5700 + 1200, 8550 + 1800)}}
    sharpen = ['--sharpen-amount', '0.5', '--sharpen-radius', '0.8', '--sharpen-threshold', '0.016']
    with held('edge'):
        for turn, sizes in arms.items():
            for arm, (w, h) in sizes.items():
                d = W / 'edge' / ('%s-%g' % (arm, -turn))
                d.mkdir(parents=True, exist_ok=True)
                (d / 'result.strehl-edits.json').write_text(json.dumps(base), encoding='utf-8')
                half = (h / 9504 / 2, w / 6336 / 2)
                (d / 'result.strehl-plate.json').write_text(json.dumps({'format': 1, 'plate': {
                    'min': [0.5 - half[0], 0.5 - half[1]], 'max': [0.5 + half[0], 0.5 + half[1]],
                    'angle_deg': -90.0 - turn, 'turns': 3}}), encoding='utf-8')
                a = [run / 'master.tiff', '--recipe', d / 'result.strehl-edits.json', '--side-files', *PRE, 'Print']
                develop(CLI, a, d / 'plain.tif')
                develop(CLI, a + sharpen, d / 'full.tif')
                develop(CLI, a + ['--long-edge', h // 3] + sharpen, d / 'third.tif')
    import numpy as np
    import tifffile
    for turn in arms:
        for kind, off in (('plain', (900, 600)), ('full', (900, 600)), ('third', (300, 200))):
            a, b = (tifffile.memmap(W / 'edge' / ('%s-%g' % (arm, -turn)) / (kind + '.tif')) if False else
                    tifffile.imread(W / 'edge' / ('%s-%g' % (arm, -turn)) / (kind + '.tif')) for arm in ('edge', 'wide'))
            h, w, _ = a.shape
            c = b[off[0]:off[0] + h, off[1]:off[1] + w]
            diff = np.abs(a.astype(np.int32) - c.astype(np.int32)).max(2)
            ys, xs = np.nonzero(diff)
            rim = np.minimum.reduce([ys, xs, h - 1 - ys, w - 1 - xs]) if len(ys) else np.zeros(0)
            margin = b.copy()
            margin[off[0]:off[0] + h, off[1]:off[1] + w] = 0
            keep('edge %g %s' % (turn, kind), {'size': [w, h], 'wide': [b.shape[1], b.shape[0]], 'pixels differing': int(len(ys)),
                 'largest, 16-bit codes': int(diff.max()), 'deepest inside the frame edge, px': int(rim.max()) if len(rim) else None,
                 'lit pixels added outside': int((margin.max(2) > 0).sum())})
elif phase == 'old':
    n = 'green-gold-scarab'
    d = W / 'runs-old'
    shutil.rmtree(d, ignore_errors=True)
    run = d / RUN[n]
    run.mkdir(parents=True)
    for k in KEEP:
        if (W / 'runs-a' / RUN[n] / k).exists():
            shutil.copyfile(W / 'runs-a' / RUN[n] / k, run / k)
    shutil.copyfile(LIB / RUN[n] / 'result.strehl-edits.json', run / 'result.strehl-edits.json')
    plate, edits = run / 'result.strehl-plate.json', run / 'result.strehl-edits.json'
    res = {}
    with held('old'):
        with Desk('old-1-new', UI, d, W / 'exports-old') as k:
            k.open(n)
            k.call({'operation': 'set_plate', 'frame': geometry(n)})
            k.wait(lambda s: s.get('photo_ready') and plate.exists(), label='plate saved')
            time.sleep(3)
        res['1 this build'] = {'plate': sha(plate), 'edits': sha(edits), 'edits as published': edits.read_bytes() ==
                               (LIB / RUN[n] / 'result.strehl-edits.json').read_bytes()}
        before = edits.read_bytes()
        with Desk('old-2-c24', C24 / 'Strehl.exe', d, W / 'exports-old') as k:
            s = k.open(n)
            res['2 candidate 24 opens'] = {'error': s.get('error'), 'crop': s['development'].get('crop'), 'notices': s.get('notices')}
            k.call({'operation': 'set_adjustments', 'adjustments': {'exposure': 0.25}})
            k.wait(lambda s: s.get('photo_ready') and edits.read_bytes() != before, label='candidate 24 saved')
            time.sleep(3)
        res['2 candidate 24 saved'] = {'plate': sha(plate), 'exposure': json.loads(edits.read_text(encoding='utf-8'))['global'].get('exposure'),
                                       'files': sorted(p.name for p in run.iterdir())}
        with Desk('old-3-new', UI, d, W / 'exports-old') as k:
            s = k.open(n)
            res['3 this build again'] = {'plate': s['plate'], 'exposure': s['development']['global']['exposure'], 'error': s.get('error')}
    res['plate untouched'] = res['1 this build']['plate'] == res['2 candidate 24 saved']['plate']
    keep('old', res)
