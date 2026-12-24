"""The same panes as one file that turns in any browser: python page.py out.html [height px]"""
import sys, base64, io, json, numpy as np, cv2
from PIL import Image
import compose as c
from sheet import encode, FONTS
H = int(sys.argv[2]) if len(sys.argv) > 2 else 1000
def web(rgba):
    r = c.shrink(rgba, H / rgba.shape[0]); a = np.clip(r[..., 3:], 0, 1); rgb = encode(r[..., :3] / np.maximum(a, 1e-4))
    b = io.BytesIO(); Image.fromarray((np.dstack([rgb, a]) * 255 + .5).astype(np.uint8), 'RGBA').save(b, 'WEBP', quality=84, method=6); return 'data:image/webp;base64,' + base64.b64encode(b.getvalue()).decode()
P = [dict(name=p.name, mark=p.mark, does=p.does, wide=p.wide, on=p.on, img=web(p.rgba)) for p in c.scene()]
f = lambda n: base64.b64encode(open(FONTS + n, 'rb').read()).decode()
html = open('page.tmpl.html', encoding='utf8').read().replace('%PANES%', json.dumps(P)).replace('%SERIF%', f(c.NAME_I)).replace('%SANS%', f(c.FACT)).replace('%SANSM%', f(c.FACT_M))
open(sys.argv[1], 'w', encoding='utf8').write(html); print(len(html) / 1e6, 'MB')
