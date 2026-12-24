"""The two areas of timing 8 on the photograph, each with its outline or path drawn over what it gives back.   python draw8.py"""
from common import *
from exports import command, OUT
from PIL import Image, ImageDraw
with held('two small pictures', 10.0):
    tiles = []
    for arm in ('off', 'lasso256', 'stroke'):
        out = OUT / (arm + '.png'); OUT.mkdir(parents=True, exist_ok=True); out.unlink(missing_ok=True)
        r = subprocess.run(command('dfly', 'tiff', 1, arm, out, True), env=ENV, capture_output=True, text=True, creationflags=0x4000)
        if r.returncode: raise SystemExit(r.stderr[-500:])
        i = Image.open(out).convert('RGB').resize((768, 512)); out.unlink()
        if arm != 'off':
            q = json.load(open(S / f'rec/new/dfly-{arm}.strehl-edits.json'))['regions'][0]['shape']; p = [(x * 768, y * 512) for x, y in q['points']]
            ImageDraw.Draw(i).line(p + ([p[0]] if arm == 'lasso256' else []), fill=(80, 230, 190), width=1)
        tiles.append(i)
    o = Image.new('RGB', (768 * 3 + 16, 512), 'white')
    for k, i in enumerate(tiles): o.paste(i, (k * 776, 0))
    o.save(S / 'shots/timing-areas.png')
