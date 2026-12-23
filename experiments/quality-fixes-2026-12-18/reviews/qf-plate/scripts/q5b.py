"""Question 5, second half: senseless input. Phases: cli | desk"""
from q2 import plate_of, side
from rv import *  # noqa: F403

SIZE = (9504, 6336)


def cli():
    base = json.loads((LIB / GOLD / 'result.strehl-edits.json').read_text(encoding='utf-8'))
    m = LIB / GOLD / 'master.tiff'
    good = plate_of(SIZE, (4752, 3168), (9000, 12000), 3)
    cases = {
        'zero width': {**good, 'max': [good['min'][0], good['max'][1]]},
        'negative size': {**good, 'min': good['max'], 'max': good['min']},
        'angle 1e9': {**good, 'angle_deg': 1e9},
        'angle 46': {**good, 'angle_deg': 46.0},
        'turns 7': {**good, 'turns': 7},
        'turns -1': {**good, 'turns': -1},
        'null in min': {**good, 'min': [None, 0.0]},
        'huge numbers': {**good, 'min': [-1e300, -1e300], 'max': [1e300, 1e300]},
        '60,000 x 60,000 px': plate_of(SIZE, (4752, 3168), (60000, 60000), 0),
        '4.1 x the area': plate_of(SIZE, (4752, 3168), (9504 * 2.05, 6336 * 2), 3),
        'wholly outside, upright': plate_of(SIZE, (40000, 40000), (3000, 3000), 0),
        'wholly outside, tilted': plate_of(SIZE, (40000, 40000), (3000, 3000), 12),
        'one pixel': plate_of(SIZE, (4752, 3168), (1, 1), 12),
        'a thin line, 65,000 x 3,600 px': plate_of(SIZE, (4752, 3168), (65000, 3600), 5),
        'the largest allowed, 4 x the area': plate_of(SIZE, (4752, 3168), (9504 * 2 - 2, 6336 * 2 - 2), 3),
        'the largest allowed, Web': plate_of(SIZE, (4752, 3168), (9504 * 2 - 2, 6336 * 2 - 2), 3),
        'photograph\'s own size, no plate, for scale': None,
        'photograph\'s own size, no plate, Web': None,
    }
    res = {}
    with held('q5 senseless plates', 20):
        for name, pl in cases.items():
            d = side('q5/' + re.sub(r'\W+', '-', name), base, pl)
            web = 'Web' in name
            f = develop(NCLI, [m, '--recipe', d / 'result.strehl-edits.json', '--side-files', *PRE, 'Web' if web else 'Print'], d / ('o.avif' if web else 'o.tif'), ok=False)
            l = develop.last
            res[name] = {'exit': l['exit'], 's': l['s'], 'peak GB': l['peak_gb'], 'wrote': f.exists(), 'stopped by me': l['stopped'],
                         'says': [x for x in l['text'].strip().splitlines() if x.strip()][-1][-260:] if l['exit'] else '', 'panicked': 'panicked' in l['text']}
            say(name, res[name])
            if 'outside' in name and f.exists():
                import tifffile
                res[name]['largest value'] = int(tifffile.imread(f, key=0).max())
            f.unlink(missing_ok=True)
    keep('senseless plates, command line', res)


def desk():
    copies = W / 'runs-q5'
    run = copy_run(P, copies)
    F = run / 'result.strehl-plate.json'
    res = {}
    with held('q5 senseless plates, desktop'):
        with Desk('q5', NUI, copies, W / 'exports-q5') as d:
            s = d.open(P)
            ok = {'center': [4752, 3168], 'size': [6000, 9000], 'turn_deg': 10}
            cases = {'size 0': {'size': [0, 9000]}, 'negative size': {'size': [-6000, 9000]}, 'turn 1e9': {'turn_deg': 1e9}, 'turn null': {'turn_deg': None},
                     '60,000 px a side': {'size': [60000, 60000]}, 'wholly outside': {'center': [90000, 90000]}, 'centre 1e300': {'center': [1e300, 0]},
                     'size 1e-9': {'size': [1e-9, 1e-9]}, 'turn 720.5': {'turn_deg': 720.5}, 'good': {}}
            for n, c in cases.items():
                rc, o = d.call({'operation': 'set_plate', 'frame': {**ok, **c}}, ok=False)
                time.sleep(1.5)
                _, s = d.snap()
                res[n] = {'exit': rc, 'says': re.sub(r'\s+', ' ', o)[-300:] if rc else '', 'frame after': (s.get('plate') or {}).get('frame'), 'error': s.get('error'), 'file': F.exists()}
                say(n, res[n])
            for n, c in {'fill 0': {'fill': 0}, 'fill 9': {'fill': 9}, 'aspect 0:3': {'aspect': '0:3'}, 'aspect words': {'aspect': 'golden'}}.items():
                rc, o = d.call({'operation': 'place_plate', **c}, ok=False)
                res['place ' + n] = {'exit': rc, 'says': re.sub(r'\s+', ' ', o)[-300:] if rc else ''}
        # Damaged side files, opened by the desktop.
        damaged = {'cut short': b'{"format": 1, "plate": {"min": [', 'newer format': json.dumps({'format': 2, 'plate': plate_of(SIZE, (4752, 3168), (6000, 9000), 10)}).encode(),
                   'unknown fields': json.dumps({'format': 1, 'plate': plate_of(SIZE, (4752, 3168), (6000, 9000), 10), 'colour': 'black'}).encode(),
                   'angle 1e9': json.dumps({'format': 1, 'plate': {**plate_of(SIZE, (4752, 3168), (6000, 9000), 10), 'angle_deg': 1e9}}).encode(),
                   '60,000 px a side': json.dumps({'format': 1, 'plate': plate_of(SIZE, (4752, 3168), (60000, 60000), 0)}).encode()}
        for n, b in damaged.items():
            F.write_bytes(b)
            with Desk('q5-' + n.split()[0].replace(',', ''), NUI, copies, W / 'exports-q5') as d:
                s = d.open(P)
                g = {**s['development']['global'], 'exposure': 0.31}
                d.call({'operation': 'set_adjustments', 'adjustments': g}, ok=False)
                time.sleep(4)
                _, s = d.snap()
                r = {'frame': (s.get('plate') or {}).get('frame'), 'error': s.get('error'), 'notices': [x.get('text', x) if isinstance(x, dict) else x for x in s.get('notices') or []],
                     'edit saved': abs((edits(run)['global'].get('exposure') or 0) - 0.31) < 1e-5, 'file untouched after an edit': F.exists() and F.read_bytes() == b}
                rc, o = d.call({'operation': 'set_plate', 'frame': ok}, ok=False)
                time.sleep(3)
                r['a new plate over it'] = {'exit': rc, 'says': re.sub(r'\s+', ' ', o)[-300:] if rc else '', 'file untouched': F.exists() and F.read_bytes() == b,
                                            'left in the folder': sorted(p.name for p in run.glob('*plate*'))}
                if 'unknown' in n and F.exists():
                    r['unknown field kept'] = 'colour' in json.loads(F.read_text())
                g['exposure'] = 0.2
                res['file ' + n] = r
                say(n, r)
            F.unlink(missing_ok=True)
    keep('senseless plates, desktop', res)


{'cli': cli, 'desk': desk}[sys.argv[1]]()
