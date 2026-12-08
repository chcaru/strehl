# python pasted.py <off master> <on master> [ratio] [floor] [top]
"""Light the glint layer pastes where the election has none: 16 px blocks (master px) whose mean
luminance on the 'on' master is more than <ratio> (default 10) times the 'off' master's and above
<floor> (default 0.02, linear; the renders' tone white is about 0.7). A compacted glint does not
qualify: the election holds the glint's light (as a disc) in the same block. Prints the count,
the area and the top blocks with their colour."""
import sys
import numpy as np, tifffile

A = tifffile.memmap(sys.argv[1]); B = tifffile.memmap(sys.argv[2])
ratio = float(sys.argv[3]) if len(sys.argv) > 3 else 10.0
floor = float(sys.argv[4]) if len(sys.argv) > 4 else 0.02
top = int(sys.argv[5]) if len(sys.argv) > 5 else 10
H, W = A.shape[:2]
LW = np.array([0.2126, 0.7152, 0.0722], np.float32)
out = []
for y0 in range(0, H - H % 16, 512):
    y1 = min(y0 + 512, H - H % 16)
    a = np.asarray(A[y0:y1, :W - W % 16, :3]); b = np.asarray(B[y0:y1, :W - W % 16, :3])
    h, w = a.shape[:2]
    r = lambda v: v.reshape(h // 16, 16, w // 16, 16, 3).mean(axis=(1, 3))
    ma, mb = r(a), r(b)
    la, lb = ma @ LW, mb @ LW
    sel = (lb > ratio * np.maximum(la, 1e-6)) & (lb > floor)
    for by, bx in zip(*np.nonzero(sel)):
        out.append((float(lb[by, bx] / max(la[by, bx], 1e-6)), bx * 16, y0 + by * 16,
                    mb[by, bx].round(3).tolist(), ma[by, bx].round(4).tolist()))
out.sort(reverse=True)
print(f'{len(out)} blocks ({len(out) * 256} master px, {100 * len(out) * 256 / (H * W):.3f} % of the frame) '
      f'with on > {ratio} x off and on > {floor}')
for g, x, y, cb, ca in out[:top]:
    print(f'  x {x} y {y}: on/off {g:.0f}, on RGB {cb}, off RGB {ca}')
