"""A small made master, for the examples and the tests: it is written by this program and holds nobody's picture.

The shell of a beetle, 600 x 900 upright, on its side in the file as the rig's are: dark skin with grain and pits, a
violet mirror, glints, a hair. `ground` is 'black' (velvet, as under the rig) or 'pale' (a sheet of blue paper).
"""
import json

import cv2
import numpy as np
import tifffile

from . import closed

WIDE, HIGH = 600, 900
PLACES = {'pit': (180, 430), 'mirror': (380, 420), 'glint': (300, 250), 'hair': (90, 300), 'skin': (300, 640),
          'ground': (30, 860)}


def light(ground='black', soft=False):
    """The upright picture, linear BT.709, 1.0 the sensor's white. `soft` spreads its glints, as a render without the
    glint layer does."""
    r = np.random.default_rng(4)
    y, x = np.mgrid[0:HIGH, 0:WIDE].astype(np.float32)
    grain = lambda s: (lambda g: g / g.std())(cv2.GaussianBlur(r.normal(size=(HIGH, WIDE)).astype(np.float32), (0, 0), s))
    base = np.array([.0004, .0005, .0006], np.float32) if ground == 'black' else np.array([.16, .24, .36], np.float32)
    a = np.empty((HIGH, WIDE, 3), np.float32)
    a[:] = base * (1 + .03 * grain(1))[..., None]
    d = np.hypot((x - 300) / 215, (y - 450) / 380)
    shell = np.clip((1 - d) * 120, 0, 1)[..., None]
    skin = np.array([.020, .026, .017], np.float32) * np.exp(.3 * grain(1.2) + .2 * grain(6))[..., None] * (1.6 - d)[..., None]
    for px, py in [(180, 430), (240, 560), (200, 700), (260, 340)]:
        skin *= (1 - .8 * np.exp(-((x - px) ** 2 + (y - py) ** 2) / 160))[..., None]
    mirror = np.clip((1 - np.hypot((x - 380) / 60, (y - 420) / 130)) * 12, 0, 1)[..., None]
    skin = skin * (1 - mirror) + mirror * np.array([.42, -.01, .60], np.float32) * (1 + .15 * grain(2))[..., None]
    a = a * (1 - shell) + skin * shell
    for gx, gy in [(300, 250), (340, 620), (220, 480)]:
        s = 3.5 if soft else 1.4
        a += (1.6 * (1.4 / s) ** 2 * np.exp(-((x - gx) ** 2 + (y - gy) ** 2) / (2 * s * s)))[..., None] * np.array([1, .95, .8], np.float32)
    hair = np.abs((x - 90) + .3 * (y - 300))
    a += (np.clip(1.6 - hair, 0, 1) * (np.abs(y - 300) < 90) * .10)[..., None]
    return np.maximum(a, -.02).astype(np.float32)


def crossed():
    """The same shell under a crossed polariser, moved a little: no glare, a mirror that is deep and dark, hairs that the harsh
    light drowns; and fewer pits. It lies as `CROSSED_BY` says."""
    r = np.random.default_rng(9)
    y, x = np.mgrid[0:HIGH, 0:WIDE].astype(np.float32)
    a = light()
    low = np.minimum(a, .05)                        # what glares is gone
    d = np.hypot((x - 380) / 60, (y - 420) / 130)
    mirror = np.clip((1 - d) * 12, 0, 1)[..., None]
    low = low * (1 - mirror) + mirror * np.array([.012, .004, .05], np.float32) * (1 + .1 * r.normal(size=(HIGH, WIDE, 1)).astype(np.float32))
    px, py = FILLED                                 # a pit that this light fills: only the harsh one shows it
    soft = np.exp(-(((x - px) ** 2 + (y - py) ** 2) / 900) ** 2)[..., None]
    low = low * (1 - soft) + np.median(low[py - 40:py + 40, px - 40:px + 40], (0, 1)) * soft
    for hx in HAIRS:
        across = np.abs((x - hx) + .2 * (y - 640))
        low += (np.clip(1.4 - across, 0, 1) * (np.abs(y - 640) < 60) * .06)[..., None]
    (s, t), turn = CROSSED_BY
    c, q = np.cos(np.radians(turn)), np.sin(np.radians(turn))
    # The place of the other picture is where this one's lies: moved by s, t and turned about the middle.
    M = np.array([[c, -q, WIDE / 2 + s - c * WIDE / 2 + q * HIGH / 2], [q, c, HIGH / 2 + t - q * WIDE / 2 - c * HIGH / 2]])
    return cv2.warpAffine(low, M, (WIDE, HIGH), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)


CROSSED_BY = (3.3, -2.6), .12                       # pixels to the right and down, degrees
HAIRS = (290, 302, 370)                             # x at y 640, on dark skin
FILLED = (240, 560)


def made_crossed(folder):
    """The photograph that `stack('made crossed')` opens."""
    if not (folder / 'master.tiff').is_file():
        write(folder / 'master.tiff', crossed())
    _sign(folder)
    return {'renders': [str(folder)], 'turn': 1}


def _sign(folder):
    """Say beside a photograph that the bench drew it. In BENCH_STORE a layer may be laid on such a one without its person's
    word, for it is in nobody's library (library-keeps.rs in strehl-edit)."""
    sign = folder / 'made-by-the-bench.json'
    closed.keep(sign, lambda f: f.write(b'{"made_by": "scripts/bench/small.py"}\n'))


def write(path, a, turn=1):
    """A linear master as Strehl writes one."""
    path.parent.mkdir(parents=True, exist_ok=True)
    lum = a @ np.array([.2126, .7152, .0722], np.float32)
    base = {'black': float(np.percentile(lum, .5)) * .5, 'white': float(np.percentile(lum, 99.5)) * 1.2, 'contrast': .55,
            'exposure_gain': 1.0, 'shoulder': .8}
    tifffile.imwrite(path, np.ascontiguousarray(np.rot90(a, -turn)), photometric='rgb', metadata=None, rowsperstrip=9,
                     software='Strehl scene-linear master v1',
                     description='Strehl scene-linear master v1; RGB32Float; BT.709 primaries; D65; linear transfer; '
                                 'unclipped pre-tone values; 1.0 is sensor-normalized reference white.\nDisplayBaseline: '
                                 + json.dumps(base))
    return path


def made_with_settings(folder, of):
    """The photograph that `stack('made with settings')` opens: one render of `made(of)`, and beside it the settings that
    a desktop leaves with a photograph that it saved. A history of its steps can lie beside those."""
    import shutil
    settings = folder / 'master.strehl-edits.json'
    folder.mkdir(parents=True, exist_ok=True)
    with closed.alone(settings):                    # the settings that somebody has changed since are not laid again
        if settings.is_file():
            return {'renders': [str(folder)], 'turn': 1, 'settings': str(settings)}
        made(of)
        shutil.copyfile(of / 'layer-on' / 'master.tiff', folder / 'master.tiff')
        sliders = ('exposure', 'contrast', 'highlights', 'shadows', 'whites', 'blacks', 'vibrance', 'saturation', 'temperature',
                   'tint')
        text = json.dumps({'version': 1, 'global': dict.fromkeys(sliders, 0.0), 'regions': [], 'hdr': {
            'reference_white_nits': 203.0, 'peak_nits': 1000.0, 'quality': 90, 'speed': 6}})
        closed.keep(settings, lambda f: f.write(text.encode()))
    _sign(folder)
    return {'renders': [str(folder)], 'turn': 1, 'settings': str(settings)}


def made(folder):
    """The photograph that `stack('made')` opens: three renders of one made shell, and where they came from."""
    folder.mkdir(parents=True, exist_ok=True)
    with closed.alone(folder / 'done'):
        if (folder / 'done').is_file():
            return {'renders': [str(folder)], 'turn': 1, 'master': 'layer-on'}
        write(folder / 'layer-on' / 'master.tiff', light())
        write(folder / 'layer-off' / 'master.tiff', light(soft=True))
        write(folder / 'nobody-knows' / 'master.tiff', light(soft=True) * np.float32(1.02))
        from .photograph import fingerprint
        for name, switches in (('layer-on', {'STREHL_GLINT_LAYER_RING': 'layer'}), ('layer-off', {'STREHL_GLINT_LAYER': 'off'})):
            m = folder / name / 'master.tiff'
            (folder / name / 'run.json').write_text(json.dumps({
                'set': switches, 'exe_sha256': 'made by small.py', 'master_sha256': fingerprint(m)}), 'utf-8')
        (folder / 'done').write_text('')
    return {'renders': [str(folder)], 'turn': 1, 'master': 'layer-on'}


def laid(folder, w, light, switches):
    """A master that holds the finished light of a window's place, dark round it, and an older run.json that names `switches`: for examples
    and tests of what a whole render is held against. Written anew each time. Gives its file."""
    from .photograph import fingerprint
    folder = closed.folder(folder)
    (x, y, wide, high), (W, H), v = w._place, w._size, np.asarray(getattr(light, 'light', light), np.float32)
    whole = np.full((H, W, 3), .0005, np.float32)
    whole[y:y + high, x:x + wide] = np.rot90(v, -w.turn)
    file = write(folder / 'master.tiff', whole, turn=0)
    (folder / 'run.json').write_text(json.dumps({'set': switches, 'exit': 0, 'exe_sha256': 'made by small.py', 'master_sha256': fingerprint(file)}), 'utf-8')
    return file
