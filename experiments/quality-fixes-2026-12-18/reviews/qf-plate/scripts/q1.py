"""Question 1. Phases: noplate | states | crops | desk"""
import math

import numpy as np

from rv import *  # noqa: F403

FIX = ['--artist', 'x', '--copyright', 'x', '--date-time', '2026-01-01T00:00:00']
SIZE = (9504, 6336)


def tilted(cx, cy, w, h, angle):
    """What the old straighten gives: the frame shrunk about its centre until it fits (Crop::fit_inside), as f32."""
    s, c = math.sin(math.radians(angle)), math.cos(math.radians(angle))
    px = [cx * SIZE[0], cy * SIZE[1]]
    half = [w * SIZE[0] / 2, h * SIZE[1] / 2]
    ext = [half[0] * abs(c) + half[1] * abs(s), half[0] * abs(s) + half[1] * abs(c)]
    k = min(1.0, *[min(px[i], SIZE[i] - px[i]) / ext[i] for i in range(2)])
    if k < 1:
        k *= 1 - 1e-6
    f = lambda v: float(np.float32(v))
    return {'min': [f(cx - w / 2 * k), f(cy - h / 2 * k)], 'max': [f(cx + w / 2 * k), f(cy + h / 2 * k)], 'angle_deg': f(angle)}


STATES = {
    'tilt-plus': tilted(0.47, 0.52, 0.55, 0.6, 7.3),
    'tilt-minus-touching': tilted(0.5, 0.5, 1.0, 1.0, -12.6),
    'tilt-45': tilted(0.52, 0.5, 0.7, 0.7, 45.0),
    'edge': {'min': [0.0, 0.0], 'max': [float(np.float32(0.6217)), float(np.float32(0.7131))]},
    'far-edge': {'min': [float(np.float32(0.3333)), float(np.float32(0.127))], 'max': [1.0, 1.0]},
    'tilt-tiny': tilted(0.5, 0.5, 1.0, 1.0, 0.1),
}
ST = W / 'states'
phase = sys.argv[1]
if phase == 'noplate':
    run = copy_run(P, W / 'runs')
    a = [run / 'master.tiff', '--recipe', run / 'result.strehl-edits.json', '--seed-ground-key', *PRE]
    for preset in ('HDR', 'Web'):
        with held('noplate ' + preset):
            y = develop(OCLI, a + [preset, *FIX], W / 'same' / (preset + '-c24.avif'))
            x = develop(NCLI, a + [preset, *FIX], W / 'same' / (preset + '-new.avif'))
        keep('no plate %s' % preset, {'equal': sha(x) == sha(y), 'bytes': x.stat().st_size, 'sha256': sha(x)})
elif phase == 'states':
    # Candidate 24's own desktop saves each state.
    copies = W / 'runs-states'
    run = copy_run(P, copies)
    base = json.loads((LIB / P / 'result.strehl-edits.json').read_text(encoding='utf-8'))
    with held('states'):
        with Desk('states-c24', OUI, copies, W / 'exports-states') as d:
            d.open(P)
            for name, crop in STATES.items():
                before = (run / 'result.strehl-edits.json').read_bytes()
                _, s = d.snap()
                d.call({'operation': 'set_develop', 'recipe': {**s['development'], 'crop': crop}})
                d.wait(lambda s: s.get('photo_ready') and (run / 'result.strehl-edits.json').read_bytes() != before, label=name)
                time.sleep(2)
                to = ST / name
                to.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(run / 'result.strehl-edits.json', to / 'result.strehl-edits.json')
                keep('state ' + name, {'asked': crop, 'saved': edits(to)['crop'], 'files': sorted(p.name for p in run.glob('*.strehl-*'))})
elif phase == 'crops':
    run = W / 'runs' / P
    for name in STATES:
        r = {}
        with held('crops ' + name):
            for preset, ext in [('Print', 'tif')] + ([('HDR', 'avif'), ('Web', 'avif')] if name in ('tilt-plus', 'tilt-minus-touching') else [('Web', 'avif')] if name == 'edge' else []):
                a = [run / 'master.tiff', '--recipe', ST / name / 'result.strehl-edits.json', '--seed-ground-key', *PRE, preset, *FIX]
                y = develop(OCLI, a, W / 'crops' / name / ('%s-c24.%s' % (preset, ext)))
                x = develop(NCLI, a, W / 'crops' / name / ('%s-new.%s' % (preset, ext)))
                r[preset] = {'equal': sha(x) == sha(y), 'bytes': x.stat().st_size, 'sha256': sha(x)}
        keep('crop ' + name, r)
elif phase == 'desk':
    # The new desktop opens each of candidate 24's states: what it shows, whether the file changes, and its exports.
    copies = W / 'runs-desk'
    run = copy_run(P, copies)
    for name in ('tilt-plus', 'tilt-minus-touching', 'edge'):
        shutil.copyfile(ST / name / 'result.strehl-edits.json', run / 'result.strehl-edits.json')
        before = (run / 'result.strehl-edits.json').read_bytes()
        r = {}
        exports = W / 'exports-desk' / name
        shutil.rmtree(exports, ignore_errors=True)
        with held('desk ' + name):
            with Desk('desk-' + name, NUI, copies, exports) as d:
                s = d.open(P)
                r['frame shown'] = s['plate']['frame']
                r['error'], r['notices'] = s.get('error'), s.get('notices')
                time.sleep(3)
                r['file unchanged by opening'] = (run / 'result.strehl-edits.json').read_bytes() == before
                if name != 'edge':
                    d.export_ticked()
                    time.sleep(2)
                # An unrelated edit and its undo: the crop's own numbers must stay.
                d.call({'operation': 'set_adjustments', 'adjustments': {**s['development']['global'], 'contrast': 33.0}})
                d.wait(lambda s: s.get('photo_ready') and edits(run)['global'].get('contrast') == 33.0, label='edit')
                r['crop after an edit is the same'] = edits(run)['crop'] == edits(ST / name)['crop']
                r['no plate file'] = not (run / 'result.strehl-plate.json').exists()
        with held('desk-cli ' + name):
            for f in sorted(exports.glob('*.avif')):
                preset = f.stem.rsplit('-', 1)[1]
                y = develop(OCLI, [W / 'runs' / P / 'master.tiff', '--recipe', ST / name / 'result.strehl-edits.json', '--seed-ground-key', *PRE, preset,
                                   '--artist', 'x', '--copyright', 'x', '--date-time', modify_date(f)], W / 'crops' / name / (preset + '-c24-dated.avif'))
                r[preset + ', new desktop equals candidate 24'] = sha(f) == sha(y)
        keep('desk ' + name, r)
