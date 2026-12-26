import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import subprocess, glob, os, json, numpy as np
from PIL import Image
B = r'G:\strehl-work\tb-wild2\bundle'; O = r'G:\strehl-work\tb-review-wild2\frames'; os.makedirs(O, exist_ok=True)
for f in sorted(glob.glob(B + r'\*.mp4')):
    n = os.path.basename(f)[:-4]
    j = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', f], capture_output=True, text=True).stdout)
    v = j['streams'][0]
    raw = open(f, 'rb').read(); fast = raw.find(b'moov') < raw.find(b'mdat')
    W, H = v['width'], v['height']
    print('==', n, len(j['streams']), 'streams', v['codec_name'], v['profile'], v['level'], v['pix_fmt'], v.get('color_range'), v.get('color_transfer'), W, H, v['avg_frame_rate'], v['nb_frames'], j['format']['duration'], os.path.getsize(f), 'faststart', fast)
    # whole decode at quarter size grey: change per frame, plus corner levels at full size
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', f, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    N = int(v['nb_frames']); want = set(int((i + .5) * N / 6) for i in range(6)); prev = None; d = []; k = 0; small = []; med = []; edges = []; first = None
    while True:
        b = p.stdout.read(W * H * 3)
        if len(b) < W * H * 3: break
        a = np.frombuffer(b, np.uint8).reshape(H, W, 3)
        g = a[::3, ::3].astype(np.int16)
        if first is None: first = g
        if prev is not None: d.append(float(np.abs(g - prev).mean()))
        prev = g
        if k in want:
            small.append(Image.fromarray(a).resize((W // 2, H // 2), Image.LANCZOS)); Image.fromarray(a).save(f'{O}\\{n}-{k}.png')
            m = a.max(2); h = np.bincount(m.ravel(), minlength=256) / m.size
            med.append((k, [round(float(h[:t].sum()), 3) for t in (1, 2, 4, 9)], [int(np.median(m[y0:y0 + 40, x0:x0 + 40])) for y0 in (0, H - 40) for x0 in (0, W - 40)]))
        k += 1
    p.wait()
    d = np.array(d); fps = eval(v['avg_frame_rate'])
    run = best = at = 0
    for i, x in enumerate(d):
        run = run + 1 if x < .02 else 0
        if run > best: best, at = run, i
    print('   decoded', k, 'exit', p.returncode, 'mean change med %.2f max %.2f at %d (%.1f s)' % (np.median(d), d.max(), d.argmax(), d.argmax() / fps), 'top5', [(int(i), round(float(d[i]), 1)) for i in np.argsort(d)[-5:]], 'longest still %.1f s ending %.1f' % (best / fps, at / fps), 'last-first %.2f' % float(np.abs(prev - first).mean()))
    for m in med: print('   ', m)
    s = Image.new('RGB', (W // 2 * 3, H // 2 * 2))
    for i, x in enumerate(small): s.paste(x, ((i % 3) * (W // 2), (i // 3) * (H // 2)))
    s.save(f'{O}\\sheet-{n}.jpg', quality=90)
print('STILLS')
Image.MAX_IMAGE_PIXELS = None
for f in sorted(glob.glob(B + r'\*.jpg') + glob.glob(B + r'\*.png')):
    im = Image.open(f); a = np.asarray(im.convert('RGB')); m = a.max(2); h = np.bincount(m.ravel(), minlength=256) / m.size
    H, W = m.shape
    print(os.path.basename(f), im.size, im.info.get('icc_profile') is not None, [round(float(h[:t].sum()), 3) for t in (1, 2, 4, 9)], [int(np.median(m[y0:y0 + 40, x0:x0 + 40])) for y0 in (0, H - 40) for x0 in (0, W - 40)])
