"""Develop a master with a plain recipe through `strehl develop`, 2,400 px, turned upright.   python -B dev.py <master> <out.jpg> exposure=2 highlights=-60 ..."""
import json, os, subprocess, sys, cv2, numpy as np, tifffile      # noqa: E401
from PIL import Image
m, out, kv = sys.argv[1], sys.argv[2], dict(a.split('=') for a in sys.argv[3:])
g = dict(exposure=0., contrast=0., highlights=0., shadows=0., whites=0., blacks=0., vibrance=0., saturation=0., temperature=0., tint=0.) | {k: float(v) for k, v in kv.items()}
r = dict(version=1, regions=[], hdr=dict(reference_white_nits=203., peak_nits=1000., quality=100, speed=6), spatial=[]); r['global'] = g      # noqa: E702
stem = out[:-4]; json.dump(r, open(stem + '.recipe.json', 'w'), indent=1)      # noqa: E702
env = {k: v for k, v in os.environ.items() if not k.upper().startswith('STREHL_')} | dict(LOCALAPPDATA='C:/strehl-scratch/impl/qf-c27/local', STREHL_CACHE_DIR='G:/strehl-work/qf-c27/work/develop-cache')
p = subprocess.run(['G:/strehl-work/qf-c27/target/release/strehl.exe', 'develop', m, '--recipe', stem + '.recipe.json', *([] if os.environ.get('NO_KEY') else ['--seed-ground-key']), '--long-edge', '2400', '--sharpen-amount', '0.4', '--out', stem + '.tiff'], env=env, capture_output=True, text=True)
print(out, 'exit', p.returncode, (p.stdout + p.stderr)[-700:] if p.returncode else ''); assert not p.returncode      # noqa: E702
a = tifffile.imread(stem + '.tiff'); a = a / (65535 if a.dtype == np.uint16 else 255)      # noqa: E702
if os.environ.get('MATCH'):      # onto the harsh picture's framing: the measured similarity of the two masters (crossed27.py register)
    k = json.load(open('crossed/register.json')); f = a.shape[1] / 9504; c = np.array([a.shape[1] / 2 - .5, a.shape[0] / 2 - .5]); A = np.array([[1 + k['scale'], -k['turn']], [k['turn'], 1 + k['scale']]])      # noqa: E702
    a = np.clip(cv2.warpAffine(a.astype(np.float32), np.column_stack([A, c - A @ c + np.array([k['dx'], k['dy']]) * f]), a.shape[1::-1], flags=cv2.INTER_LANCZOS4 | cv2.WARP_INVERSE_MAP), 0, 1)
a = np.rot90(a, 1)
Image.fromarray((a * 255 + .5).astype(np.uint8)).save(out, quality=95, subsampling=0); os.remove(stem + '.tiff'); print(a.shape)      # noqa: E702
