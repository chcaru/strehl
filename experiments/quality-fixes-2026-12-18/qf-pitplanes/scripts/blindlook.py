"""The blind look at the finished pictures (rules.md, 5). python -B blindlook.py make | score
A card: left, the judge's shot in the middle, right; 96 px at 4x, one light for all three; where the middle of the shot is under 30 of 255 all three are shown two stops up and the card says so."""
from common import *
import hashlib, secrets, pictures
from PIL import Image, ImageDraw
O = D / 'blind'; K = P / 'home/blind-key.json'; H = 48
def cut(a, k): v = np.load(D / f'dev-{a}.npz')[k]; m = v.shape[0] // 2; return v[m - H:m + H, m - H:m + H]
def show(v, up):
    a = v / 65535.; a = np.where(a < .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4) * (4 if up else 1); a = np.clip(a, 0, 1); a = np.where(a < .0031308, a * 12.92, 1.055 * a ** (1 / 2.4) - .055)
    return (a * 255 + .5).astype('u1').repeat(4, 0).repeat(4, 1)
if sys.argv[1] == 'make':
    O.mkdir(exist_ok=True); r = np.random.default_rng(secrets.randbits(64)); ks = [f"{p['x']}-{p['y']}" for p in pictures.ALL]; rows = []
    for k in ks: rows.append((k, *(('cure', 'mine') if r.random() < .5 else ('mine', 'cure')), 'pair'))
    rows += [(k, b, a, 'swapped') for k, a, b, _ in [rows[i] for i in r.permutation(len(ks))[:6]]]
    rows += [(ks[i], a, a, 'twin') for i, a in zip(r.permutation(len(ks))[:4], ('cure', 'mine', 'cure', 'mine'))]
    rows += [(ks[i], *(('cure', 'placebo') if r.random() < .5 else ('placebo', 'cure')), 'placebo') for i in r.permutation(len(ks))[:8]]
    rows = [rows[i] for i in r.permutation(len(rows))]; K.write_text(json.dumps(rows))
    for at in range(0, len(rows), 4):
        page = Image.new('RGB', (3 * 4 * 2 * H + 16, 4 * (4 * 2 * H + 22)), (60, 60, 60)); d = ImageDraw.Draw(page)
        for q, (k, a, b, _) in enumerate(rows[at:at + 4]):
            up = np.median(cut('shot', k)[..., 1]) / 257 < 30; y = q * (8 * H + 22)
            d.text((4, y + 4), f'card {at + q + 1}{"   two stops up" if up else ""}      LEFT                                    THE SHOT                                   RIGHT', fill='white')
            for c, v in enumerate((a, 'shot', b)): page.paste(Image.fromarray(show(cut(v, k), up)), (c * (8 * H + 8), y + 22))
        page.save(O / f'page-{at // 4 + 1:02d}.png')
    print(len(rows), 'cards'); sys.exit()
ans = json.loads((O / 'answers.json').read_text()); print('answers', hashlib.sha256((O / 'answers.json').read_bytes()).hexdigest()[:16]); rows = json.loads(K.read_text()); six = {f'{x}-{y}' for x, y in __import__('rule').SIX}; T = {}
for n, (k, a, b, kind) in enumerate(rows, 1):
    v = ans[str(n)]; won = {'L': a, 'R': b, '=': 'same'}[v]; T.setdefault((kind, 'six' if k in six else 'lot') if kind == 'pair' else (kind,), []).append((k, won))
for t, v in T.items(): print(t, len(v), {w: sum(q[1] == w for q in v) for w in {q[1] for q in v}}, [q for q in v] if t[0] != 'pair' else {w: [q[0] for q in v if q[1] == w] for w in ('cure', 'same')})
first = dict(q for t in T if t[0] == 'pair' for q in T[t]); print('repeated with sides swapped, the same answer:', sum(first[k] == w for k, w in T[('swapped',)]), 'of', len(T[('swapped',)]))
