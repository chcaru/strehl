"""Insert: main's program (c4d11aaaf) against the head's (30251c878) on my own made stack, engine defaults and the owner's fuller settings, card and processor; and a stack with one shot changed, so every comparison can fail."""
import sys, shutil; from w import *
S = G/'made/mine'; O = G/'made/bytes'; O.mkdir(parents=True, exist_ok=True)
if not S.is_dir(): subprocess.run([sys.executable, '-B', str(G/'py/mystack.py'), str(S), '16'], check=True)
T = G/'made/changed'
if not T.is_dir():
    shutil.copytree(S, T); E = [json.loads(l) for l in (T/'events.jsonl').read_text().splitlines()]; f = [q for q in E if q['data']['tier'] == 'base']; a, b = f[7]['data']['response']['files'][0], f[9]['data']['response']['files'][0]
    old = a['sha256']; shutil.copyfile(T/b['name'], T/a['name']); data = bytearray((T/a['name']).read_bytes()); a['sha256'] = hashlib.sha256(data).hexdigest(); (T/'events.jsonl').write_text(''.join(json.dumps(q)+'\n' for q in E), newline='\n')
    C = [json.loads(l) for l in (T/'transfer-receipts.jsonl').read_text().splitlines()]
    for q in C:
        if q['logical_name'] == a['name']: q['sha256'] = a['sha256']
    (T/'transfer-receipts.jsonl').write_text(''.join(json.dumps(q)+'\n' for q in C), newline='\n')
def run(tag, exe, stack, dev, more):
    o = O/tag; o.mkdir(exist_ok=True); [q.unlink() for q in o.iterdir() if q.is_file()]
    r = call('stack', stack, '--merge', 'pyramid', '--srgb', '--out', o/'photo.tiff', '--linear-master', o/'master.tiff', exe=G/'bin'/exe, STREHL_GPU_FOLD='auto' if dev == 'card' else 'off', STREHL_OPTICAL_RESTORE_CUTOFF='0.62,0.70,0.80', **more); (o/'log.txt').write_text(r.stdout+r.stderr, encoding='utf8')
    return {p.name: p for p in sorted(o.iterdir()) if p.suffix in ('.tiff', '.tif')}
def pages(p):
    with tifffile.TiffFile(p) as t: return [np.array(q.asarray()) for q in t.pages]
def diff(a, b):
    out = []
    for n in sorted(set(a) | set(b)):
        if n not in a or n not in b: out.append(f'{n}: only in one'); continue
        u, v = pages(a[n]), pages(b[n]); out.append(f'{n} {[q.shape for q in u]}: {sum(int((p != q).sum()) if p.shape == q.shape else -1 for p, q in zip(u, v))} values differ, file the same bytes {a[n].read_bytes() == b[n].read_bytes()}')
    return out
D = dict(STREHL_DEPTH_MAP='on', STREHL_PIXEL_SHIFT='remosaic'); FULL = D | dict(STREHL_PIXEL_SHIFT='remosaic', STREHL_PIXEL_SHIFT_ASSEMBLY='refused', STREHL_RESTORE_GLINTS='carry', STREHL_TONE_GROUND='key', STREHL_GROUND_REGION='robust', STREHL_HIGHLIGHT_SHIFT='fallback', STREHL_ALIGN_TILES='infocus')
for dev in ('card', 'processor'):
    for t, more in (('defaults and the depth map', D), ('the owner\'s fuller settings', FULL)):
        m = run('m', 'main.exe', S, dev, more); f = run('f', 'f7.exe', S, dev, more); print(dev, '|', t, '|', *diff(m, f), sep='\n   ', flush=True)
        l = (O/'f/log.txt').read_text(encoding='utf8'); print('   ', [q[:110] for q in l.splitlines() if q.startswith(('glint layer', 'optical rest', 'depth map'))][:5])
    c = run('c', 'f7.exe', T, dev, FULL); print(dev, '| one shot changed, must differ |', *diff(m, c), sep='\n   ', flush=True)
