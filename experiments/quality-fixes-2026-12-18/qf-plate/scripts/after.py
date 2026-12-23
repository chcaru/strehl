"""After the review: the panel on the review's two bad cases and on a good one, with this build. Scratch copies only."""
import shutil
import sys

from common import *  # noqa: F403
from PIL import Image

UI = REL / 'strehl-ui.exe'
A = pathlib.Path('C:/strehl-scratch/impl/qf-sternocera/stage-c')
WINGS = 'strehl-1795715293316-42828-0'
KEEP = ('master.tiff', 'result.tiff', 'result.strehl-edits.json', 'region-recipe.json', 'render.log', 'evidence.strehl', 'live.strehl',
        'result.four-shot-groups.json')
CASES = {'doubt-beetle': (A / 'out/A', A / 'recipes/A.json', 'open'), 'doubt-wings': (LIB / WINGS, None, 'open'),
         'doubt-none-green-gold': (LIB / RUN['green-gold-scarab'], None, 'open')}
with held('panel shots', 10.0):
    for name, (src, edits, state) in CASES.items():
        base = W / 'runs-s' / name
        shutil.rmtree(base, ignore_errors=True)
        run = base / (src.name if src.name.startswith('strehl-') else WINGS)
        run.mkdir(parents=True)
        for n in KEEP:
            if (src / n).exists():
                shutil.copyfile(src / n, run / n)
        if edits:
            shutil.copyfile(edits, run / 'result.strehl-edits.json')
        d = W / 'desk' / ('after-%s-%d' % (name, int(time.time())))
        d.mkdir(parents=True)
        r = subprocess.run([sys.executable, '-I', MINCAT, str(SETTINGS / 'projects.json'), str(base), str(d / 'c.projects.json'), run.name], capture_output=True, text=True)
        if r.returncode:
            raise SystemExit(r.stderr)
        (d / 'capture.json').write_text(json.dumps({'controller': 'http://127.0.0.1:9', 'pairing_key': '0' * 48, 'lan': '127.0.0.0/8',
                                                    'receiver_config': str(d / 'receiver.json')}), encoding='utf-8')
        png = W / 'shots' / (name + '.png')
        png.unlink(missing_ok=True)
        rc, o, e = ctl(UI, d / 'ready.json', 'screenshot', '--png', png, '--open-run', run, '--catalog', d / 'c.projects.json',
                       '--capture-settings', d / 'capture.json', '--size', '1680x1050', '--theme', 'graphite', '--route', 'develop', '--crop-tool', state, timeout=280)
        say('after', name, 'exit', rc, (o + e)[-400:] if rc else '')
        shutil.rmtree(base, ignore_errors=True)
