"""Product exports for the finish fixes, one arm per process (switches are read once).

python exports_fix.py <name> <master.tiff> <recipe.json> <outdir> <cx> <cy> [jpeg]
  web-mitchell        Web size (long edge 2546), Mitchell, no sharpening, AVIF Rec.2020 PQ q100 speed 6
  web-lanczos-off     the same with Lanczos 3                       (STREHL_LANCZOS_CLAMP=off)
  web-lanczos-on      the same with Lanczos 3, clamped to its lobe   (STREHL_LANCZOS_CLAMP=on)
  hdr-clamp           2048 px crop at (cx, cy), the owner's HDR preset at speed 6 (STREHL_HDR_GAMUT=off)
  hdr-blend           the same crop                                  (STREHL_HDR_GAMUT=blend)
  jpeg-off / jpeg-on  (with `jpeg`) the crop as sRGB JPEG q100        (STREHL_DITHER=off / tpdf)
AVIFs are decoded with ffmpeg/libdav1d via the av01 OBU stream (experiments/avif-encoder-2026-12-05/
avif-extract.py), to yuv444p10le. Every run also strips the scale bar.
"""
import sys, json, subprocess, pathlib, copy, os
EXE = 'C:/strehl-scratch/sw/finish/target/release/examples/finish-fix.exe'
EXTRACT = str(pathlib.Path(__file__).resolve().parents[2] / 'avif-encoder-2026-12-05' / 'avif-extract.py')
name, master, recipe_path, out = sys.argv[1], sys.argv[2], sys.argv[3], pathlib.Path(sys.argv[4])
cx, cy = int(sys.argv[5]), int(sys.argv[6])
want_jpeg = len(sys.argv) > 7 and sys.argv[7] == 'jpeg'
W, H = 9504, 6336
out.mkdir(parents=True, exist_ok=True)
recipe = json.loads(pathlib.Path(recipe_path).read_text()); recipe.pop('scale_bar', None)
hdr = {'format': 'avif', 'color_space': 'rec2020', 'hdr': True, 'quality': 100, 'speed': 6}
web = dict(hdr, resize={'long_edge': 2546, 'filter': 'mitchell'})
x0, y0 = min(max(0, cx - 1024), W - 2048), min(max(0, cy - 1024), H - 2048)
rc = copy.deepcopy(recipe); rc['crop'] = {'min': [x0 / W, y0 / H], 'max': [(x0 + 2048) / W, (y0 + 2048) / H]}
lz = copy.deepcopy(web); lz['resize']['filter'] = 'lanczos3'
jpg = {'format': 'jpeg', 'color_space': 'srgb', 'hdr': False, 'quality': 100}
jobs = [('web-mitchell', recipe, web, {}), ('web-lanczos-off', recipe, lz, {'STREHL_LANCZOS_CLAMP': 'off'}),
        ('web-lanczos-on', recipe, lz, {'STREHL_LANCZOS_CLAMP': 'on'}),
        ('hdr-clamp', rc, hdr, {'STREHL_HDR_GAMUT': 'off'}), ('hdr-blend', rc, hdr, {'STREHL_HDR_GAMUT': 'blend'})]
if want_jpeg:
    jobs += [('jpeg-off', rc, jpg, {'STREHL_DITHER': 'off'}), ('jpeg-on', rc, jpg, {'STREHL_DITHER': 'tpdf'})]
log = []
for tag, rcp, st, env_arm in jobs:
    ext = 'jpg' if st['format'] == 'jpeg' else 'avif'
    rp, sp, ap = out / f'{tag}.recipe.json', out / f'{tag}.settings.json', out / f'{tag}.{ext}'
    rp.write_text(json.dumps(rcp)); sp.write_text(json.dumps(st))
    if ap.exists():
        ap.unlink()
    env = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_')}
    env.update(env_arm)
    p = subprocess.run([EXE, 'export', master, str(rp), str(sp), str(ap)], capture_output=True, text=True, env=env)
    rec = {'tag': tag, 'env': env_arm, 'rc': p.returncode, 'report': p.stdout.strip(), 'err': p.stderr[-500:],
           'crop_px': [x0, y0, x0 + 2048, y0 + 2048] if rcp is rc else None}
    if p.returncode == 0 and ext == 'avif':
        subprocess.run([sys.executable, EXTRACT, str(ap), str(out / f'{tag}.obu')], check=True, capture_output=True)
        q = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'obu', '-i', str(out / f'{tag}.obu'), '-f', 'rawvideo',
                            '-pix_fmt', 'yuv444p10le', str(out / f'{tag}.yuv')], capture_output=True, text=True)
        rec['ffmpeg_rc'] = q.returncode
        (out / f'{tag}.obu').unlink()
    log.append(rec)
    print(json.dumps(rec)[:400], flush=True)
(out / 'exports.json').write_text(json.dumps(log, indent=1))
