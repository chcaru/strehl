"""The newcomer's three renders: `ground` (the cure), `p` (the new render moved by 0.05 px along upright y, its records true to its file) and `q` (the new render as it is)."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import glob, hashlib, json, pathlib, re, shutil, numpy as np, tifffile
W = pathlib.Path('G:/strehl-work'); O = W / 'tb-review-masters/try'; N = next((W / 'qf-scarabglints/whole/green-scarab').glob('hand-*')); C = W / 'qf-pitcard/whole/scarab-cure3'
sha = lambda p: hashlib.file_digest(open(p, 'rb'), 'sha256').hexdigest(); run = json.loads((N / 'run.json').read_text('utf-8'))
log = '\n'.join(l for l in (N / 'render.log').read_text('utf-8', errors='replace').splitlines() if re.match(r'gpu fold  |optical restore|\s+[RGB]: cutoff|detail  ', l))
for name, src in (('ground', C), ('p', N), ('q', N)):
    d = O / name; d.mkdir(exist_ok=True); shutil.copyfile(src / 'master.tiff', d / 'master.tiff')
    if name == 'p':
        m = tifffile.memmap(d / 'master.tiff', mode='r+'); f = np.fft.rfftfreq(m.shape[1]).astype(np.float32)[None, :, None]
        for a in range(0, len(m), 256): m[a:a + 256] = np.fft.irfft(np.fft.rfft(np.array(m[a:a + 256]), axis=1) * np.exp(-2j * np.pi * .05 * f).astype(np.complex64), n=m.shape[1], axis=1).astype(np.float32)
        m.flush(); del m
    s = sha(d / 'master.tiff')
    if name == 'ground': old = json.loads((C / 'run.json').read_text('utf-8')); (d / 'run.json').write_text(json.dumps({'set': {k: v for k, v in old['set'].items() if '\\' not in str(v) and '/' not in str(v)}, 'exit': 0, 'exe_sha256': old['exe_sha256'], 'master_sha256': s}))
    else:
        r = {k: run[k] for k in ('switches', 'exit', 'stopped', 'capture_unchanged', 'key')} | {'master': s}; r['switches'] = {k: v for k, v in r['switches'].items() if '\\' not in str(v) and '/' not in str(v)}; (d / 'run.json').write_text(json.dumps(r))
        (d / 'master.tiff.made.toml').write_text(re.sub(r'picture_sha256 = "\w+"', f'picture_sha256 = "{s}"', (N / 'master.tiff.made.toml').read_text('utf-8')), 'utf-8'); (d / 'render.log').write_text(log, 'utf-8')
    print(name, s[:12])
