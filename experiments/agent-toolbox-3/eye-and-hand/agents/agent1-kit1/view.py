"""view.py plate.png out.png [x y w h]: a plate, or a native crop of it, small enough to read."""
import sys
from PIL import Image
i = Image.open(sys.argv[1]).convert('RGB')
print(i.size)
if len(sys.argv) > 3:
    x, y, w, h = map(int, sys.argv[3:7]); i = i.crop((x, y, x + w, y + h))
else:
    i.thumbnail((1500, 1500), Image.LANCZOS)
i.save(sys.argv[2])
