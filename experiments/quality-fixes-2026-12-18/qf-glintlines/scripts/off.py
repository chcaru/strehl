"""Line O: the made stack of pits-whole (kept with PITS_WHOLE_KEEP=1), rendered by the base build and by mine with the switch unset and off; every
picture file (master, photograph, depth), card and processor, today's layer and the ring with radius 8. off.py <root of the made stack>"""
import hashlib, os, pathlib, shutil, subprocess, sys
ME = pathlib.Path('G:/strehl-work/qf-glintlines'); R = pathlib.Path(sys.argv[1]); out = ME/'off'; out.mkdir(exist_ok=True); bad = 0
BASE = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_')} | dict(LOCALAPPDATA=str(ME/'local'), TEMP=str(ME/'tmp'), TMP=str(ME/'tmp'), STREHL_CACHE_DIR=str(R/'cache'), STREHL_WARPMAP=str(R/'map.txt'), STREHL_PIXEL_SHIFT='remosaic', STREHL_DEPTH_MAP='on', STREHL_DECODE_THREADS='4', STREHL_READ_AHEAD_MB='2048', STREHL_PYRAMID_WORKERS='2')
def go(name, exe, sets):
    o = out/name; shutil.rmtree(o, ignore_errors=True); o.mkdir(); a = [str(ME/'bin'/exe), 'stack', str(R/'made'), '--merge', 'pyramid', '--srgb', '--out', str(o/'photo.tiff'), '--linear-master', str(o/'master.tiff')]
    p = subprocess.run(a, env=BASE | sets | {'STREHL_HIGHLIGHT_REPORT': str(o/'h.jsonl')}, capture_output=True); said = p.stderr.decode('utf8', 'replace'); (o/'said.txt').write_text(said, encoding='utf8')
    if p.returncode: raise SystemExit(f'{name}: {said[-1500:]}')
    return {f.name: hashlib.sha256(f.read_bytes()).hexdigest()[:16] for f in sorted(o.iterdir()) if f.suffix in ('.tiff', '.tif', '.png')}, 'accumulated on the device' in said
for ring in ({}, dict(STREHL_GLINT_LAYER_RING='layer', STREHL_GLINT_LAYER_RADIUS='8')):
    for fold in ('off', 'on'):
        t = f"{'ring8' if ring else 'today'}-{'card' if fold == 'on' else 'processor'}"; s = ring | {'STREHL_GPU_FOLD': fold}
        b, card = go(f'{t}-base', 'base.exe', s); print(t, 'on the card' if card else 'on the processor', b, flush=True)
        for v in ({}, {'STREHL_GLINT_LAYER_SPARE': 'off'}, {'STREHL_GLINT_LAYER_SPARE': 'vouched'}):
            m, c = go(f"{t}-mine-{v.get('STREHL_GLINT_LAYER_SPARE', 'unset')}", sys.argv[2], s | v); same = m == b; want = v.get('STREHL_GLINT_LAYER_SPARE') != 'vouched'; bad += same != want or c != card
            print('   ', v or 'unset', 'same as base' if same else 'differs: '+' '.join(k for k in b if m.get(k) != b[k]), flush=True)
raise SystemExit(bad)
