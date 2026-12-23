"""The rehearsal picture: the specimen as it stands and as it would look after the turn the program would ask for.

    python -B ghost.py RAWS_DIR OUT_DIR SURVEY REHEARSE.json

From the survey's frames alone. The draft picture is laid on the survey's relief, turned rigidly by the angles found in
rehearse.py (about the body's middle), and seen again from the camera (parallel view). What the camera never saw stays
grey: the rehearsal must not invent it. Writes ghost-<survey>.png (now | after the turn, with the outline asked for) and prints
the sides the turned specimen would still run off.
"""
import json
import pathlib
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as nd

import draft
import verdict as v


def main(raws, out, survey, rehearsed):
    raws, out = pathlib.Path(raws), pathlib.Path(out)
    r = json.loads(pathlib.Path(rehearsed).read_text())
    f, s, c = v.load(raws / (survey + '.npz'))
    m, _ = v.outline(c[:, 3].max(0))
    at, ok, _ = v.depth(c, f, m)
    rgb, _ = draft.compose(c, s)
    h, w = m.shape
    # relief over the cells, in cells: tiles without detail take the nearest that has it, then smoothed
    i = nd.distance_transform_edt(~ok, return_distances=False, return_indices=True)
    z = nd.gaussian_filter(nd.median_filter(at[tuple(i)], 3), 1)
    zc = nd.zoom(z, (h / z.shape[0], w / z.shape[1]), order=1)[:h, :w]
    k = r['depth_px_a_unit'] / v.CELL
    zc = (zc - np.median(at[ok])) * k
    ty, tx = np.radians(r['turn_degrees_survey'])
    y, x = np.nonzero(m)
    p = np.stack([y - y.mean(), x - x.mean(), zc[m]])
    # undo the slope along the rows, then along the columns
    cy, sy, cx, sx = np.cos(ty), np.sin(ty), np.cos(tx), np.sin(tx)
    a = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    b = np.array([[1, 0, 0], [0, cx, sx], [0, -sx, cx]])
    q = b @ a @ p
    res = {'depth_now_units': float(np.subtract(*np.percentile(p[2], (98, 2))) / k), 'depth_turned_units': float(np.subtract(*np.percentile(q[2], (98, 2))) / k)}
    yy, xx = q[0] + y.mean(), q[1] + x.mean()
    order = np.argsort(q[2])                    # the nearest part is written last
    img = np.full((h, w, 3), np.nan, np.float32)
    iy, ix = np.round(yy).astype(int), np.round(xx).astype(int)
    keep = (iy >= 0) & (iy < h) & (ix >= 0) & (ix < w)
    sel = order[keep[order]]
    img[iy[sel], ix[sel]] = rgb[y[sel], x[sel]]
    hole = np.isnan(img[..., 0])
    solid = nd.binary_closing(~hole, np.ones((3, 3)), 2)
    near = nd.distance_transform_edt(hole, return_distances=False, return_indices=True)
    fill = img[tuple(near)]
    fill[~solid] = 0
    res['cuts_now'] = len(v.cuts(m))
    res['cuts_turned'] = v.cuts(solid)
    res['share_now'], res['share_turned'] = float(m.mean()), float(solid.mean())
    now, then = draft.shown(rgb, 4.0), draft.shown(fill, 4.0)
    for pic, mask in ((then, m),):
        edge = mask ^ nd.binary_erosion(mask)
        pic[edge] = (110, 110, 100)
    edge = solid ^ nd.binary_erosion(solid)
    now[edge] = (230, 180, 80)
    sheet = np.concatenate([draft.upright(now), np.full((w, 6, 3), 44, np.uint8), draft.upright(then)], 1)
    Image.fromarray(sheet.copy()).save(out / ('ghost-%s.png' % survey))
    print(json.dumps(res, indent=1))
    (out / ('ghost-%s.json' % survey)).write_text(json.dumps(res, indent=1) + '\n')


if __name__ == '__main__':
    main(*sys.argv[1:])
