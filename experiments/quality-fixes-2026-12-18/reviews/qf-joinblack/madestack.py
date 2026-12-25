"""A made stack of this review's own: coloured glints, shots with their own small shifts and gains, a far shorter exposure with its own shift, and glints that clip that too.
    python -B madestack.py make <folder> [planes]            writes the stack and its map (the digest is put in by `run`)
    python -B madestack.py run <program> <main program> <folder>
`run` renders it with the switch unset (both programs) and at `long`, on the processor and on the card, and says which bytes are alike; then the inputs that must fail: one sample of one shot changed by one code, `long` against unset."""
import hashlib
import json
import os
import pathlib
import re
import struct
import subprocess
import sys

import numpy as np

W, H, MARGIN, BLACK = 640, 512, 8, 512
MOVED = ((0, 0), (1, 0), (1, 1), (0, 1))
RES = (((0, 0), (.12, -.07), (-.05, .15), (.2, .1)), ((.05, .03), (-.1, .12), (.17, -.04), (0, .11)))
GAINS = ((1, 1.004, .997, 1.002), (1, 1.013, .99, 1.017))
APART = (.31, -.22)                                                              # the shorter exposure lies here
CODE = ((25 << 16) | 10, (1 << 16) | 32)                                          # 2.5 s and 1/32 s: 80 times
SEED = 20261225


def dng(a):
    """One strip of the camera whose noise the engine knows, by the public tag list."""
    h, w = a.shape
    s = lambda *v: (3, struct.pack('<%dH' % len(v), *v))
    l = lambda *v: (4, struct.pack('<%dI' % len(v), *v))
    t = lambda v: (2, v.encode() + b'\0')
    one = (1, 1, 0, 1, 0, 1, 0, 1, 1, 1, 0, 1, 0, 1, 0, 1, 1, 1)
    tags = [(254, l(0)), (256, l(w)), (257, l(h)), (258, s(16)), (259, s(1)), (262, s(32803)), (271, t('SONY')), (272, t('ILCE-7CR')), (273, l(1024)), (274, s(1)), (277, s(1)), (278, l(h)), (279, l(2 * w * h)),
            (33421, s(2, 2)), (33422, (1, bytes((0, 1, 1, 2)))), (34665, l(960)), (50706, (1, bytes((1, 4, 0, 0)))), (50708, t('ILCE-7CR')), (50714, s(BLACK)), (50717, s(15360)),
            (50721, (10, struct.pack('<18i', *one))), (50728, (5, struct.pack('<6I', *[1] * 6))), (50778, s(21)), (50829, l(MARGIN, MARGIN, h - MARGIN, w - MARGIN))]
    head, far = b'II*\0\x08\0\0\0' + struct.pack('<H', len(tags)), b''
    at = len(head) + 12 * len(tags) + 4
    size = {1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 10: 8}
    for tag, (kind, b) in tags:
        head += struct.pack('<HHI', tag, kind, len(b) // size[kind])
        if len(b) <= 4:
            head += b.ljust(4, b'\0')
        else:
            head += struct.pack('<I', at + len(far))
            far += b + b'\0' * (len(b) % 2)
    head = (head + b'\0' * 4 + far).ljust(960, b'\0')
    head += struct.pack('<HHHIHH', 1, 34855, 3, 1, 100, 0) + b'\0' * 4
    return head.ljust(1024, b'\0') + a.astype('<u2').tobytes()


def glints():
    r = np.random.default_rng(SEED)
    inks = ((1, 1, 1), (1, .08, .05), (.06, 1, .1), (.05, .1, 1), (1, .7, .2), (.15, .8, 1))
    out = []
    for k in range(60):
        out.append((r.uniform(20, W - 20), r.uniform(20, H - 20), r.uniform(.8, 5), 15871 * r.choice([1.05, 1.3, 2, 5, 20, 70, 140]), inks[k % 6], r.uniform(3, 9)))
    return out


def light(x, y, c, plane):
    """The scene's light of colour c at scene places x, y (master px)."""
    g = (90, 140, 60)[c] * (1 + .4 * np.sin(x * .9 + 1.3 * c) * np.sin(y * .7) + .3 * np.sin(x * .23 - y * .31))
    g = g + (2500, 6000, 1800)[c] * (np.sin(x * .021 + 1) * np.sin(y * .027) > .55)
    g = g + 13000 * ((abs(x - 320) < 40) & (abs(y - 60) < 30)) * (1 + .12 * np.sin(x * 2.1))   # bright and not clipped
    for gx, gy, size, top, ink, sharp in glints():
        far = abs(plane - sharp)
        s = .55 + .5 * far
        d = np.hypot(x - gx, y - gy)
        g = g + ink[c] * top * (size / (size + 1.5 * far)) ** 2 / (1 + np.exp(np.clip((d - size - .6 * far) / s * 1.6, -50, 50)))
    return g


def make(folder, planes):
    d = folder / 'made'
    d.mkdir(parents=True)
    r = np.random.default_rng(SEED + 1)
    w, h = W + 2 * MARGIN, H + 2 * MARGIN
    y, x = np.mgrid[:h, :w]
    colour = y % 2 + x % 2
    events, receipts, n, firsts = '', '', 0, []
    for j in range(planes):
        for e, code in enumerate(CODE):
            files = []
            for k, (dx, dy) in enumerate(MOVED):
                n += 1
                px = x - MARGIN + dx + RES[e][k][0] + e * APART[0]
                py = y - MARGIN + dy + RES[e][k][1] + e * APART[1]
                v = np.choose(colour, [light(px, py, c, j) for c in range(3)]) * GAINS[e][k] / (80 if e else 1)
                v = v + r.normal(size=v.shape) * np.sqrt(1.78 + .404 * v)
                a = np.clip(np.round(v + BLACK), 0, 16383)
                name = 'shot-%04d.ARW' % n
                (d / name).write_bytes(dng(a))
                if not e and not k:
                    firsts.append(name)
                sha = '%064x' % n
                receipts += json.dumps({'logical_name': name, 'sha256': sha, 'durable': True, 'ok': True}) + '\n'
                files.append({'name': name, 'plane': j + 1, 'sha256': sha, 'group_id': 'g%d-%d' % (j, code), 'member_index': k + 1, 'members': 4})
            events += json.dumps({'event': 'capture_buffered', 'data': {'target': 1000 + 10 * j, 'tier': 'highlight' if e else 'base', 'exposure': {'iso': 100, 'shutter': code}, 'response': {'files': files}}}) + '\n'
    (d / 'events.jsonl').write_text(events)
    (d / 'transfer-receipts.jsonl').write_text(receipts)
    bits = lambda v: struct.pack('>d', v).hex()
    rows = ''.join('%d placed %s %s %s %s\n' % (j, bits(1 + 1e-5 * j), bits(3e-6 * j), bits(.037 * j), bits(-.021 * j)) for j in range(planes))
    (folder / 'map.txt').write_text('strehl-warpmap 1\nstack-name made\nstack-digest DIGEST\nframes %d\nplane %dx%d\nreference 0\nstrategy made\nresampler catmull-rom\nheldout-px none\ncycle-floor-px none\nnote made placements, not a solution\n%send %d\n' % (planes, W // 2, H // 2, rows, planes), newline='\n')


def call(program, args, folder, **more):
    own = {'LOCALAPPDATA': str(folder / 'cache'), 'TEMP': str(folder / 'tmp'), 'TMP': str(folder / 'tmp'), 'STREHL_CACHE_DIR': str(folder / 'cache' / more.pop('cache', 'one'))}
    for v in own.values():
        pathlib.Path(v).mkdir(parents=True, exist_ok=True)
    env = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_')} | own | {'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_WARPMAP': str(folder / 'map.txt')} | more
    done = subprocess.run([program, *args], env=env, capture_output=True)
    return done.returncode, done.stderr.decode('utf-8', 'replace')


def render(program, folder, fold, **more):
    import tifffile
    for again in range(4):
        out = [folder / n for n in ('photo.tiff', 'master.tiff')]
        [p.unlink(missing_ok=True) for p in out]
        code, said = call(program, ['stack', str(folder / 'made'), '--merge', 'pyramid', '--srgb', '--out', str(out[0]), '--linear-master', str(out[1])], folder, STREHL_GPU_FOLD=fold, STREHL_HIGHLIGHT_REPORT=str(folder / 'short.jsonl'), **more)

        if code and 'was not re-mapped' in said:
            print('   (stopped by the upload buffer; once more)', flush=True)
            continue
        if code:
            raise SystemExit(said[-1500:])
        break
    shas = [hashlib.sha256(p.read_bytes()).hexdigest()[:16] for p in out]
    return shas, tifffile.imread(out[1]).astype(np.float64), said


def run(program, main, folder):
    m = folder / 'map.txt'
    if 'DIGEST' in m.read_text():
        m.write_text(m.read_text().replace('DIGEST', '0' * 16), newline='\n')
        code, said = call(program, ['shots', str(folder / 'made'), '--at', '0,0,64,64,1', '--map', str(m), '--planes', '0', '--out', str(folder / 'x')], folder)
        print(said[-600:])
        digest = [d for d in re.findall(r'\b[0-9a-f]{16}\b', said) if d != '0' * 16]
        m.write_text(m.read_text().replace('0' * 16 + '\nframes', digest[0] + '\nframes'), newline='\n')
    got = {}
    for fold in ('off', 'auto'):
        for name, p, more in (('main', main, {}), ('unset', program, {}), ('off', program, {'STREHL_HIGHLIGHT_EDGE': 'off'}), ('long', program, {'STREHL_HIGHLIGHT_EDGE': 'long'})):
            got[fold, name] = render(p, folder, fold, **more)
            print(fold, name, got[fold, name][0], [l.strip() for l in got[fold, name][2].splitlines() if l.startswith("gpu fold") or "planes fused" in l], flush=True)
    for a, b in ((('off', 'main'), ('off', 'unset')), (('auto', 'main'), ('auto', 'unset')), (('off', 'unset'), ('off', 'off')), (('off', 'unset'), ('auto', 'unset')), (('off', 'long'), ('auto', 'long')), (('off', 'unset'), ('off', 'long')), (('auto', 'unset'), ('auto', 'long'))):
        d = abs(got[a][1] - got[b][1])
        print('%-16s against %-16s master file %-9s light: %d of %d values apart, most %g' % (' '.join(a), ' '.join(b), 'EQUAL' if got[a][0][1] == got[b][0][1] else 'DIFFERENT', (d > 0).sum(), d.size, d.max()), flush=True)
    return got


if __name__ == '__main__':
    if sys.argv[1] == 'make':
        make(pathlib.Path(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 12)
    else:
        run(sys.argv[2], sys.argv[3], pathlib.Path(sys.argv[4]))
