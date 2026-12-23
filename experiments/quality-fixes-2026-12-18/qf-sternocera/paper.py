"""Stage P: a sheet of white paper at the subject's place, about a dozen single frames, then the whole restore.

    python -B paper.py shoot        the rig: state as found, guard, lamp and camera, hold, frames, restore, folders moved
    python -B paper.py adopt        only the last step: this session's new folders moved to caps/sternocera

Single frames, f/8, ISO 100, the focus where it is found. Run 1 is a bracket (1/30, 1/8, 1/2, 2 s). Its levels choose the
time: the brightest colour's brightest patch near 0.45 of full scale. Run 2: that time three times, 1/60, 1/250, 1/1000 s,
that time once more. If the bracket leaves the time unproved (nothing between 0.02 and 0.9), one more frame is taken.
Everything goes through jav.py (the last session's driver). Whatever fails, `jav.end` runs, and the dead-man stays armed
until every line of the restore is read back. Env: JAV_BASE.
"""
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import time

sys.dont_write_bytecode = True
import jav  # noqa: E402

TIMES = {65566: 1 / 30, 65544: 1 / 8, 327690: 0.5, 1310730: 2.0}
OPTIONS = {65544: 1 / 8, 65542: 1 / 6, 65541: 0.2, 65540: 0.25, 65539: 1 / 3, 262154: 0.4, 327690: 0.5, 393226: 0.6,
           524298: 0.8, 655370: 1.0, 851978: 1.3, 1048586: 1.6, 1310730: 2.0, 1638410: 2.5, 2097162: 3.2, 2621450: 4.0,
           3276810: 5.0, 65546: 0.1, 65549: 1 / 13, 65551: 1 / 15, 65556: 0.05, 65561: 0.04, 65566: 1 / 30}
BANDS = [65596, 65786, 66536]               # 1/60, 1/250, 1/1000 s
KEEP = pathlib.Path('C:/strehl-scratch/impl/rig/caps/sternocera')
ARCHIVE = 'C:/strehl-scratch/impl/qf-sternocera/bin/strehl-raw-archive.exe'
INSTALLED = pathlib.Path(os.environ['LOCALAPPDATA']) / 'Programs' / 'Strehl' / 'Strehl.exe'
PACKAGES = {'candidate 23': pathlib.Path('C:/strehl-scratch/impl/integration/c23/package/Strehl.exe'), 'candidate 24': jav.PACKAGE}
AIM = 0.45


def decode(straw):
    """(active area, black by channel, pattern, colour letters)."""
    import numpy as np
    import rawpy
    tmp = pathlib.Path(tempfile.mkdtemp(prefix='p-', dir=jav.BASE))
    try:
        subprocess.run([ARCHIVE, 'restore', str(straw), '--output-dir', str(tmp)], check=True, capture_output=True)
        with rawpy.imread(str(next(tmp.iterdir()))) as raw:
            return raw.raw_image_visible.copy(), np.array(raw.black_level_per_channel, float), raw.raw_pattern.copy(), \
                raw.color_desc.decode()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def patches(straw, n=64):
    """{colour: (brightest patch, darkest patch, middle)} in parts of full scale; patches of n x n sites of one colour."""
    img, black, pat, desc = decode(straw)
    out = {}
    for y in (0, 1):
        for x in (0, 1):
            b = black[pat[y, x]]
            p = img[y::2, x::2]
            h, w = p.shape[0] // n * n, p.shape[1] // n * n
            m = (p[:h, :w].reshape(h // n, n, w // n, n).mean(axis=(1, 3)) - b) / (16383 - b)
            c = desc[pat[y, x]] + ('2' if desc[pat[y, x]] + '1' in out else '1')
            out[c] = [round(float(v), 4) for v in (m.max(), m.min(), m[h // n // 2, w // n // 2])]
    return out


def frames(folder):
    """[(code, file)] in the order taken."""
    out = []
    for line in (pathlib.Path(folder) / 'events.jsonl').read_text(encoding='utf-8').splitlines():
        e = json.loads(line) if line.strip() else {}
        if e.get('event') == 'capture_buffered':
            d = e['data']
            out += [(d['exposure']['shutter'], str(pathlib.Path(folder) / (f['name'] + '.straw')))
                    for f in d['response']['files']]
    return out


def run(name, position, codes):
    """One run of single frames at one focus, a shutter for each. Returns its folder."""
    jav.guarded()
    before, s0 = jav.names_now(), jav.still()
    jav.busy_plugs(True)
    t0 = time.time()
    try:
        jav.cmd('capture_positions', positions=[position] * len(codes), kind='survey', keep_power_on=True, shutters=codes)
        s = jav.wait(lambda a: jav.started(a, s0, t0) and not a['busy'] and a['phase'] in jav.DONE
                     and not (a.get('storage') or {}).get('pending_frames'), 240, name)
    finally:
        jav.busy_plugs(False)
    new = jav.newest(before)
    with (jav.BASE / 'paper-runs.jsonl').open('a') as f:
        f.write(json.dumps({'name': name, 'codes': codes, 'position': position, 'folders': new, 'started': t0,
                            'ended': time.time(), 'watts': jav.brief(s)['watts'], 'phase': s['phase']}) + '\n')
    jav.say(name, 'took %.0f s' % (time.time() - t0), new, s['phase'], jav.brief(s)['watts'], 'W')
    if s['phase'] != 'complete' or len(new) != 1:
        raise RuntimeError('%s ended %s with folders %s: %s' % (name, s['phase'], new, s.get('message')))
    return new[0]


def tried(name, fn):
    """Once more at most, after a reconnect."""
    try:
        return fn()
    except Exception as e:  # noqa: BLE001
        jav.say(name, 'FAILED:', type(e).__name__, str(e)[:300], '- once more')
        if jav.state()['phase'] == 'fault' or not jav.state()['connected']:
            jav.recover()
        jav.expose(100, 65544, 800, 1)
        return fn()


def choose(got):
    """The time for the paper from [(seconds, brightest patch)]: read from the longest exposure under 0.9."""
    ok = [(t, m) for t, m in got if 0.02 < m < 0.9]
    if not ok:
        return None
    t, m = max(ok)
    want = t * AIM / m
    return min(OPTIONS, key=lambda c: (OPTIONS[c] > want * 1.03, abs(OPTIONS[c] - want)))


def shoot():
    jav.found()
    f = jav.kept('found')
    jav.say('installed program is', [k for k, p in PACKAGES.items() if jav.sha(p) == jav.sha(INSTALLED)] or 'neither 23 nor 24')
    kinds = [x.split()[-1] for x in f['processes'] if ' Strehl.exe ' in x]
    if kinds != ['receiver'] or (f['lens_memory'] or {}).get('kept_survey'):
        raise SystemExit('NOT STARTED: Strehl programs %s, kept survey %s' % (
            f['processes'], (f['lens_memory'] or {}).get('kept_survey')))
    on = [r for r, p in f['plugs'].items() if p['output']]
    if on:
        jav.say('found switched on already:', on, '| taken over on the root\'s word:', 'plugs-on' in sys.argv)
    if (on and 'plugs-on' not in sys.argv) or f['check'] != 1:
        raise SystemExit('NOT STARTED: a plug is on or a hold is standing')
    jav.launch()
    try:
        jav.host()
        jav.arm(time.strftime('%Y-%m-%dT%H:%M', time.localtime(time.time() + 40 * 60)))
        jav.up()
        lit = time.time()
        try:
            jav.stand()
        except Exception as e:  # noqa: BLE001 - these frames measure light, not stillness
            jav.say('the heating could not be held:', e, '- the frames go on without')
        s = jav.still()
        position = s['position']
        jav.expose(100, 65544, 800, 1)
        while time.time() - lit < 62:
            jav.beat()
            time.sleep(1)
        jav.say('focus as found', position, '| lamp lit for %.0f s' % (time.time() - lit))
        folder = tried('bracket', lambda: run('bracket', position, list(TIMES)))
        got = []
        for code, path in frames(folder):
            p = patches(path)
            top = max(v[0] for v in p.values())
            got.append((OPTIONS[code], top))
            jav.say('level at %.4f s' % OPTIONS[code], json.dumps(p))
        code = choose(got)
        if code is None:
            extra = 65616 if min(m for _, m in got) >= 0.9 else 3276810      # 1/80 s, or 5 s
            OPTIONS.setdefault(65616, 1 / 80)
            (c, path), = frames(run('bracket-more', position, [extra]))
            top = max(v[0] for v in patches(path).values())
            code = choose(got + [(OPTIONS[c], top)]) or 327690
        jav.say('the time is', OPTIONS[code], 's')
        tried('main', lambda: run('main', position, [code] * 3 + BANDS + [code]))
        jav.say('frames taken, %.0f s after the lamp was lit' % (time.time() - lit))
    except Exception as e:  # noqa: BLE001 - the restore follows in every case
        jav.say('STOPPED:', type(e).__name__, str(e)[:400])
    finally:
        jav.busy_plugs(False)
        if (jav.BASE / 'camera-found.json').exists():
            jav.end()
        else:                                   # the camera never answered: plugs, desktop and heating by the guard's own end
            jav.say('no camera state was read: the guard\'s end state instead:', jav.dm.end_state())
            (jav.BASE / 'disarm').touch()
        jav.after()
        adopt()


def adopt():
    KEEP.mkdir(exist_ok=True)
    for line in (jav.BASE / 'paper-runs.jsonl').read_text().splitlines():
        for p in map(pathlib.Path, json.loads(line)['folders']):
            if p.exists() and p.parent == jav.CAPS:
                p.rename(KEEP / p.name)
                jav.say('moved', p.name, 'to', KEEP, 'frames', len(frames(KEEP / p.name)))


if __name__ == '__main__':
    jav.BASE.mkdir(parents=True, exist_ok=True)
    jav.beat()
    {'shoot': shoot, 'adopt': adopt}[sys.argv[1]]()
