"""Question 4 and the pictures of question 7. Phases: probe | shots [name...]"""
from rv import *  # noqa: F403

EX = pathlib.Path('G:/strehl-work/qf-review-plate/target/release/examples/review-plate-outline.exe')
B = pathlib.Path('C:/strehl-scratch/impl/qf-sternocera/stage-c')
PLAIN = B / 'recipes/A.json'
TODAY = pathlib.Path('C:/strehl-scratch/impl/qf-plate/bin/today/strehl-ui.exe')


def probe():
    out = {}
    gold, weevil, p = (LIB / n for n in (GOLD, WEEVIL, P))
    e = 'result.strehl-edits.json'
    cases = {
        'beetle, key seeded': (B / 'out/A/master.tiff', PLAIN, 'seed'),
        'beetle, no key': (B / 'out/A/master.tiff', PLAIN, 'off'),
        'the review\'s photograph (dark key)': (p / 'master.tiff', p / e, 'asis'),
        'green-gold, whole': (gold / 'master.tiff', gold / e, 'asis'),
        'green-gold, right half cut away: animal on the edge': (gold / 'master.tiff', gold / e, 'asis', 0, 0, 4752, 6336),
        'green-gold, key off': (gold / 'master.tiff', gold / e, 'off'),
        'green-gold, only ground (a corner)': (gold / 'master.tiff', gold / e, 'asis', 0, 0, 1200, 900),
        'weevil, only animal (its middle)': (weevil / 'master.tiff', weevil / e, 'asis', 3800, 2800, 5800, 4000),
        'weevil, head end cut away': (weevil / 'master.tiff', weevil / e, 'asis', 0, 0, 5200, 6336),
    }
    with held('q4 outlines', 10):
        for n, a in cases.items():
            r = subprocess.run([str(EX), *map(str, a)], capture_output=True, text=True, env=ENV)
            out[n] = {'exit': r.returncode, 'out': (r.stdout + r.stderr).strip().splitlines()}
            say(n, out[n]['exit'])
            print('\n'.join(out[n]['out']))
    keep('the suggestion', out)


def tweak(run, how):
    p = run / 'result.strehl-edits.json'
    e = json.loads(p.read_text(encoding='utf-8'))
    how(e)
    p.write_text(json.dumps(e), encoding='utf-8')


def nokey(e):
    e['backdrop'] = None
    e['ground_key_seeded'] = True


def off(e):
    e['backdrop']['enabled'] = False


SHOTS = {   # name: (exe, run folder's source, edits, change, tool)
    'beetle-open': (NUI, B / 'out/A', PLAIN, None, ['--crop-tool', 'open']),
    'beetle-head': (NUI, B / 'out/A', PLAIN, None, ['--crop-tool', 'other-head']),
    'beetle-nokey': (NUI, B / 'out/A', PLAIN, lambda e: e.update(ground_key_seeded=True), ['--crop-tool', 'open']),
    'beetle-nokey-head': (NUI, B / 'out/A', PLAIN, lambda e: e.update(ground_key_seeded=True), ['--crop-tool', 'head']),
    'review-open': (NUI, LIB / P, None, None, ['--crop-tool', 'open']),
    'review-head': (NUI, LIB / P, None, None, ['--crop-tool', 'head']),
    'gold-keyoff-head': (NUI, LIB / GOLD, None, off, ['--crop-tool', 'head']),
    'old-crop-c24': (TODAY, LIB / P, W / 'states/tilt-plus/result.strehl-edits.json', None, ['--clear-to-ground']),
    'old-crop-new': (NUI, LIB / P, W / 'states/tilt-plus/result.strehl-edits.json', None, ['--crop-tool', 'open']),
}


def shots(names):
    (W / 'shots').mkdir(exist_ok=True)
    for name in names or SHOTS:
        exe, src, ed, change, tool = SHOTS[name]
        base = W / 'runs-shot'
        shutil.rmtree(base, ignore_errors=True)
        run = base / (src.name if src.name.startswith('strehl-') else P)
        run.mkdir(parents=True)
        for n in KEEP:
            if (src / n).exists():
                shutil.copyfile(src / n, run / n)
        if ed:
            shutil.copyfile(ed, run / 'result.strehl-edits.json')
        if change:
            tweak(run, change)
        cat = catalog(W / 'desk' / ('shot-%s-%d' % (name, int(time.time()))), base, W / 'exports-shot')
        png = W / 'shots' / (name + '.png')
        png.unlink(missing_ok=True)
        with held('shot ' + name, 10):
            rc, o, e = ctl(exe, cat.parent / 'ready.json', 'screenshot', '--png', png, '--open-run', run, '--catalog', cat, '--capture-settings', cat.parent / 'capture.json',
                           '--size', '1680x1050', '--theme', 'graphite', '--route', 'develop', *tool, timeout=280)
        f = run / 'result.strehl-plate.json'
        say('shot', name, 'exit', rc, (o + e)[-300:] if rc else '', 'plate', f.read_text()[:300].replace('\n', ' ') if f.exists() else None, 'crop', edits(run).get('crop'), 'key', edits(run).get('backdrop'))
        shutil.rmtree(base, ignore_errors=True)


if __name__ == '__main__':
    probe() if sys.argv[1] == 'probe' else shots(sys.argv[2:])


