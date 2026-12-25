import subprocess, os, pathlib
H = pathlib.Path('G:/strehl-work/qf-review-pitfit'); X = 'G:/strehl-work/qf-pitfit/bin/strehl-p3.exe'
base = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_')} | {k: str(H / v) for k, v in (('LOCALAPPDATA', 'local'), ('TEMP', 'tmp'), ('TMP', 'tmp'), ('STREHL_CACHE_DIR', 'cache'))}
(H / 'empty2').mkdir(exist_ok=True); (H / 'empty2/a.arw').write_bytes(b'x')
for f in ('r',):
    for more in (['--recipe-check'], []):
        r = subprocess.run([X, 'stack', str(H / 'empty2'), '--out', str(H / 'ref/m.tiff'), '--recipe', str(H / f'ref/{f}.toml'), *more], env=base, capture_output=True, text=True, errors='replace'); print(f, more, r.returncode, (r.stderr + r.stdout).strip()[-420:].replace('\n', ' / '))
