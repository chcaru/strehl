"""Which whole pieces of a trial go back to the cure: python -B judged.py <folder of the first mix> <folder for gone.npy and back.json> [number:reason ...]
Every piece of 300 px or less outside the windows that holds no core goes back by the rule; the numbers named here go back by eye. Parts of pieces stand in hand.py."""
from base import *
import csv, json                                                                # noqa: E401
folder, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True); m = np.load(folder / 'mask.npy'); up = np.ascontiguousarray(np.rot90(m, 1))
n, lab, st, mid = cv2.connectedComponentsWithStats((up >= 128).astype(np.uint8), None, None, None, 8, cv2.CV_32S); order = np.argsort(-st[1:, 4], kind='stable') + 1
why = {int(r['number']): f'no px at the clip of the long exposure, the most {float(r["core"]):.2f}' for r in csv.DictReader(open(folder / 'core.csv')) if float(r['core']) < 1} | {int(a.split(':', 1)[0]): a.split(':', 1)[1] for a in sys.argv[3:]}
_, near = cv2.distanceTransformWithLabels((lab == 0).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL); names = np.zeros(near.max() + 1, np.int32); names[near[lab > 0]] = lab[lab > 0]      # a soft edge belongs to the piece that lies nearest
gone = (up > 0) & np.isin(names[near], [order[i - 1] for i in why]); np.save(out / 'gone.npy', np.rot90(gone, -1))
back = [f'{int(mid[order[i - 1]][0])},{int(mid[order[i - 1]][1])}, {st[order[i - 1], 4]} px: {w}' for i, w in sorted(why.items())]; (out / 'back.json').write_text(json.dumps(back), 'utf-8'); print(f'{len(back)} whole pieces go back, {int(gone.sum())} px:', back)
