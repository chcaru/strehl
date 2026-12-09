"""Product exports for the finish budget (audit-finish-2026-12-08).
python exports.py <name> <master.tiff> <recipe.json> <outdir> <cx> <cy>
  hdr-crop.avif     the owner's HDR preset (Rec.2020 PQ, q100, speed 2) on a 2048 px crop at (cx, cy)
  web-*.avif        the owner's Web preset (long edge 2546, Mitchell, sharpen 0.5/0.8/0.016, speed 0)
                    and two variants: no sharpening; Lanczos 3, no sharpening
Each export is decoded with ffmpeg (libdav1d) to yuv444p10le for the comparison scripts.
"""
import sys, json, subprocess, pathlib, copy
EXE = 'C:/strehl-scratch/sw/audit-finish/target/release/examples/finish-audit.exe'
FFMPEG = 'ffmpeg'
EXTRACT = str(pathlib.Path(__file__).resolve().parents[2] / 'avif-encoder-2026-12-05' / 'avif-extract.py')
name, master, recipe_path, out = sys.argv[1], sys.argv[2], sys.argv[3], pathlib.Path(sys.argv[4])
cx, cy = int(sys.argv[5]), int(sys.argv[6])
W, H = 9504, 6336
out.mkdir(parents=True, exist_ok=True)
recipe = json.loads(pathlib.Path(recipe_path).read_text())
hdr = {'format': 'avif', 'color_space': 'rec2020', 'hdr': True, 'quality': 100, 'speed': 2}
web = {'format': 'avif', 'color_space': 'rec2020', 'hdr': True, 'quality': 100, 'speed': 0,
       'resize': {'long_edge': 2546, 'filter': 'mitchell'},
       'sharpen': {'amount': 0.5, 'radius_px': 0.8, 'threshold': 0.016}}
jobs = []
x0, y0 = max(0, cx - 1024), max(0, cy - 1024)
x0, y0 = min(x0, W - 2048), min(y0, H - 2048)
rc = copy.deepcopy(recipe)
rc.pop('scale_bar', None)
rc['crop'] = {'min': [x0 / W, y0 / H], 'max': [(x0 + 2048) / W, (y0 + 2048) / H]}
jobs.append(('hdr-crop', rc, hdr, {'crop_px': [x0, y0, x0 + 2048, y0 + 2048]}))
rw = copy.deepcopy(recipe); rw.pop('scale_bar', None)
jobs.append(('web-owner', rw, web, {}))
w2 = copy.deepcopy(web); w2.pop('sharpen')
jobs.append(('web-nosharp', rw, w2, {}))
w3 = copy.deepcopy(w2); w3['resize']['filter'] = 'lanczos3'
jobs.append(('web-lanczos', rw, w3, {}))
log = []
for tag, rcp, st, extra in jobs:
    rp, sp, ap = out / f'{tag}.recipe.json', out / f'{tag}.settings.json', out / f'{tag}.avif'
    rp.write_text(json.dumps(rcp)); sp.write_text(json.dumps(st))
    if ap.exists():
        ap.unlink()
    p = subprocess.run([EXE, 'export', master, str(rp), str(sp), str(ap)], capture_output=True, text=True)
    rec = {'tag': tag, 'rc': p.returncode, 'report': p.stdout.strip(), 'err': p.stderr[-500:], **extra}
    if p.returncode == 0:
        # ffmpeg 8.1.1 refuses this AVIF container; extract the av01 OBU stream first
        # (experiments/avif-encoder-2026-12-05/avif-extract.py), then decode with libdav1d.
        subprocess.run([sys.executable, EXTRACT, str(ap), str(out / f'{tag}.obu')], check=True, capture_output=True)
        q = subprocess.run([FFMPEG, '-v', 'error', '-y', '-f', 'obu', '-i', str(out / f'{tag}.obu'), '-f', 'rawvideo',
                            '-pix_fmt', 'yuv444p10le', str(out / f'{tag}.yuv')], capture_output=True, text=True)
        rec['ffmpeg_rc'] = q.returncode; rec['ffmpeg_err'] = q.stderr[-300:]
    log.append(rec)
    print(json.dumps(rec), flush=True)
(out / 'exports.json').write_text(json.dumps(log, indent=1))
