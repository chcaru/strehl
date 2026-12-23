"""Question 2: added black against the subject, with the owner's usual develop and Adaptive. Phases: edge | kinds | tilt-sign"""
import math

import numpy as np
import tifffile

from rv import *  # noqa: F403

SH = ['--sharpen-amount', '0.5', '--sharpen-radius', '0.8', '--sharpen-threshold', '0.016']
D = W / 'q2'
D.mkdir(exist_ok=True)


def side(name, base, plate, extra=None):
    d = D / name
    d.mkdir(parents=True, exist_ok=True)
    (d / 'result.strehl-edits.json').write_text(json.dumps({**base, **(extra or {})}), encoding='utf-8')
    f = d / 'result.strehl-plate.json'
    f.unlink(missing_ok=True)
    if plate:
        f.write_text(json.dumps({'format': 1, 'plate': plate}), encoding='utf-8')
    return d


def plate_of(size, centre, out, turn):
    """Plate::from_view."""
    deg = turn % 360
    turns = round(deg / 90)
    angle = turns * 90 - deg
    turns %= 4
    f = out[::-1] if turns % 2 else out
    return {'min': [(centre[i] - f[i] / 2) / size[i] for i in (0, 1)], 'max': [(centre[i] + f[i] / 2) / size[i] for i in (0, 1)], 'angle_deg': angle, 'turns': turns}


def cut_master(to):
    """The right half of the scarab's master, so that lit animal lies along the photograph's left edge."""
    if not to.exists():
        with tifffile.TiffFile(LIB / GOLD / 'master.tiff') as t:
            desc = t.pages[0].tags['ImageDescription'].value
            full = t.pages[0].asarray()
        tifffile.imwrite(to, full[:, 4752:].copy(), photometric='rgb', description=desc, metadata=None, rowsperstrip=16, software='Strehl scene-linear master v1')
    return to


def main(phase):
    base = json.loads((LIB / GOLD / 'result.strehl-edits.json').read_text(encoding='utf-8'))
    if phase == 'edge':
        cut = cut_master(D / 'cut.tiff')
        s, c = (4752, 6336), (2376.0, 3168.0)
        res = {'develop': {k: v for k, v in base['global'].items() if v}, 'adaptive fields': len(base['spatial'])}
        arms = {'ends': (4752, 6336, 0), 'wide': (7752, 8136, 0), 'ends-q': (6336, 4752, 90), 'wide-q': (8136, 7752, 90), 'none': None}
        pics = {}
        with held('q2 edge'):
            for arm, g in arms.items():
                d = side('edge-' + arm, base, plate_of(s, c, g[:2], g[2]) if g else None)
                a = [cut, '--recipe', d / 'result.strehl-edits.json', '--side-files', *PRE, 'Print']
                long = max(g[:2]) if g else 6336
                for kind, extra in (('plain', []), ('sharp', SH), ('third', ['--long-edge', long // 3, *SH])):
                    pics[arm, kind] = tifffile.imread(develop(NCLI, a + extra, d / (kind + '.tif'))).astype(np.int32)
        for kind in ('plain', 'sharp', 'third'):
            k = 3 if kind == 'third' else 1
            for a, b, off in (('ends', 'wide', (900 // k, 1500 // k)), ('ends-q', 'wide-q', (1500 // k, 900 // k)), ('none', 'ends', (0, 0))):
                x, y = pics[a, kind], pics[b, kind]
                h, w = x.shape[:2]
                z = y[off[0]:off[0] + h, off[1]:off[1] + w]
                out = y.copy()
                out[off[0]:off[0] + h, off[1]:off[1] + w] = 0
                shifted = y[off[0]:off[0] + h, off[1] + 1:off[1] + w + 1] if off[1] else None
                edge = x[:, 0] if '-q' not in a else x[0]
                res['%s: %s against %s' % (kind, a, b)] = {
                    'size': [w, h], 'pixels differing': int((x != z).any(2).sum()), 'largest': int(np.abs(x - z).max()),
                    'lit pixels in the edge line, median code': [int((edge.max(1) > 0).sum()), float(np.median(edge.max(1)))],
                    'added pixels not 0': int((out > 0).any(2).sum()),
                    'control, one pixel aside: differing': int((x != shifted).any(2).sum()) if shifted is not None else None}
        keep('added black, usual develop', res)
    elif phase == 'kinds':
        # Every kind of file, on a tilted plate with much added black, with a develop that lifts black as far as it goes too.
        run = LIB / GOLD / 'master.tiff'
        size, c, frame, turn = (9504, 6336), (4616.123, 3220.507), (6762, 10143), -0.7
        lifted = {'global': {**base['global'], 'exposure': 3.0, 'shadows': 100.0, 'blacks': 100.0, 'contrast': -100.0}}
        res = {}
        import imagecodecs
        gate = held('q2 file kinds')
        gate.__enter__()
        nokey = {'backdrop': None, 'ground_key_seeded': True}
        for look, extra in (('usual', None), ('lifted', lifted), ('no key', nokey), ('no key, lifted', {**lifted, **nokey})):
            d = side('kinds-' + re.sub(r'\W+', '-', look), base, plate_of(size, c, frame, turn), extra)
            a = [run, '--recipe', d / 'result.strehl-edits.json', '--side-files']
            for name, args, ext in (('tif-sharp', [*PRE, 'Print', *SH], 'tif'), ('HDR', [*PRE, 'HDR'], 'avif'), ('Web', [*PRE, 'Web'], 'avif'), ('jpg', ['--quality', '95', *SH], 'jpg'),
                                    ('jpg-2000', ['--quality', '95', '--long-edge', '2000', *SH], 'jpg'), ('png', ['--long-edge', '4000', *SH], 'png'),
                                    ('gainmap', ['--gain-map', '--quality', '95', '--speed', '6', '--long-edge', '2546'], 'avif')):
                f = d / ('%s.%s' % (name, ext))
                if look != 'usual' and name not in (('tif-sharp', 'Web') if look == 'lifted' else ('tif-sharp', 'jpg')):
                    continue
                if True:
                    develop(NCLI, a + args, f)
                if ext == 'tif':
                    p = tifffile.imread(f, key=0)
                elif ext == 'avif':
                    p = imagecodecs.avif_decode(f.read_bytes(), numthreads=6)
                elif ext == 'png':
                    p = imagecodecs.png_decode(f.read_bytes())
                else:
                    p = imagecodecs.jpeg_decode(f.read_bytes())
                h, w = p.shape[:2]
                k = frame[0] / w
                t = math.radians(turn)
                yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
                xx = (xx + 0.5 - w / 2) * k
                yy = (yy + 0.5 - h / 2) * k
                px = c[0] + xx * math.cos(t) + yy * math.sin(t)
                py = c[1] - xx * math.sin(t) + yy * math.cos(t)
                depth = np.minimum.reduce([px, size[0] - px, py, size[1] - py]) / k      # output pixels inside the photograph
                m = p.max(2)
                far = depth < -1.5
                res['%s %s' % (look, name)] = {'size': [w, h], 'dtype': str(p.dtype), 'added pixels': int(far.sum()), 'not 0': int((m[far] > 0).sum()), 'largest there': int(m[far].max()),
                                               'not 0, over 16 px out': int((m[depth < -16] > 0).sum()), 'photograph, share at exactly 0': round(float((m[depth > 2] == 0).mean()), 4)}
                say(look, name, res['%s %s' % (look, name)])
        gate.__exit__(None, None, None)
        keep('added area in every kind of file', res)
    else:
        # The author's tilted cut against the truth: is the first pixel a bright or a dark rim?
        A = pathlib.Path('C:/strehl-scratch/impl/qf-plate/proof/tilt')
        res = {}
        for kind in ('plain', 'full', 'third'):
            a, b = (tifffile.imread(A / ('%s-20' % s) / (kind + '.tif')).astype(np.int32) for s in ('cut', 'uncut'))
            n = a.shape[0]
            yy, xx = np.mgrid[0:n, 0:n] + 0.5 - n / 2
            t = math.radians(20)
            depth = xx * math.cos(t) + yy * math.sin(t)
            rim = np.maximum(abs(xx), abs(yy)) < n / 2 - 8
            r = {}
            for lo, hi in ((-1.5, -0.5), (-0.5, 0.5), (0.5, 1.5), (1.5, 2.5)):
                m = rim & (depth >= lo) & (depth < hi)
                d = (a - b)[m][:, 1]
                r['%g..%g' % (lo, hi)] = {'cut minus truth, median': float(np.median(d)), 'p5, p95': [float(v) for v in np.percentile(d, (5, 95))], 'truth median': float(np.median(b[m][:, 1])),
                                          'share brighter than the truth by over 1 %': round(float((d > 655).mean()), 3), 'cut above 1.1 x the truth': round(float((a[m][:, 1] > 1.1 * b[m][:, 1] + 200).mean()), 3)}
            res[kind] = r
        keep('tilted edge, signed', res)


if __name__ == '__main__':
    main(sys.argv[1])

