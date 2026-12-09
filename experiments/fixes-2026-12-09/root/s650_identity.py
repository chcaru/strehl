import os, subprocess, sys, pathlib, hashlib
cli = 'C:/strehl-scratch/sw/timing/target/release/strehl.exe'
out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
env = {k: v for k, v in os.environ.items() if not k.upper().startswith('STREHL_') and not k.upper().startswith('RAYON_')}
env.update({'STREHL_UI_PROGRESS': '1', 'STREHL_GPU_FOLD': 'auto', 'STREHL_TEMPORAL_ENERGY': 'off',
            'STREHL_TIFF_COMPRESS': 'deflate', 'STREHL_DEPTH_MAP': 'on', 'STREHL_ALIGN_TILES': 'infocus',
            'STREHL_HIGHLIGHT_SHIFT': 'fallback', 'STREHL_TONE_GROUND': 'key', 'STREHL_PIXEL_SHIFT': 'remosaic',
            'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused', 'STREHL_RESTORE_GLINTS': 'carry', 'STREHL_FOLD_TRACE': '1',
            'STREHL_CACHE_DIR': 'C:/strehl-scratch/sw/timing/ground/cache'})
for kv in sys.argv[2:]:
    k, v = kv.split('=', 1); env[k] = v
lock = pathlib.Path('C:/strehl-scratch/sw/locks/render.lock')
fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY); os.write(fd, b'root s650 identity check\n'); os.close(fd)
try:
    with open(out / 'render.log', 'w') as lg:
        rc = subprocess.run([cli, 'stack', 'D:/StrehlCaptures/stack-1796516720085-650', '--merge', 'pyramid', '--srgb',
                             '--out', str(out / 'result.tiff'), '--linear-master', str(out / 'master.tiff')],
                            env=env, stdout=lg, stderr=subprocess.STDOUT).returncode
finally:
    lock.unlink()
print(out.name, 'exit', rc, hashlib.sha256((out / 'result.tiff').read_bytes()).hexdigest()[:16])
