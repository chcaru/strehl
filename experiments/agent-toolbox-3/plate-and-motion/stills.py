"""The still sheet of a film: python stills.py <film.mp4> <out.jpg> <columns> <time in seconds> ..."""
import subprocess, sys
import numpy as np
from PIL import Image
film, out, cols, times = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4:]
W, H = map(int, subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', film], text=True).strip().split(','))
cells = []
for t in times:
    raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-ss', t, '-i', film, '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'])
    cells.append(np.array(Image.fromarray(np.frombuffer(raw, np.uint8).reshape(H, W, 3)).resize((W // 2, H // 2), Image.LANCZOS)))
rows = [np.concatenate(cells[i:i + cols], 1) for i in range(0, len(cells), cols)]
Image.fromarray(np.concatenate(rows, 0)).save(out, quality=88)
