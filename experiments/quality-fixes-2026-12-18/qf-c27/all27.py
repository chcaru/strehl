"""Every changed spot of hits27.py, before | after, 44 px at three times, in one sheet per animal."""
import json, cv2, numpy as np, tifffile      # noqa: E401
for animal in ('green-scarab', 'black-jewel-beetle'):
    A, B = (tifffile.memmap('G:/strehl-work/qf-c27/masters/%s/%s/master.tiff' % (animal, a), mode='r') for a in ('ring-floor', 'ring-floor-hits'))
    tiles = []
    for i, s in enumerate(json.load(open('hits-%s.json' % animal))['spots']):
        x, y = min(max(s['x'], 22), 9504 - 22), min(max(s['y'], 22), 6336 - 22)
        a, b = (np.rot90(np.asarray(m[y - 22:y + 22, x - 22:x + 22], np.float32)) for m in (A, B))
        g = .35 / max(np.percentile(b, 97), .004)      # one gain for the pair, from the picture after
        pair = [cv2.resize((np.clip(np.clip(t * g, 0, 1) ** (1 / 2.2), 0, 1) * 255).astype(np.uint8), None, fx=3, fy=3, interpolation=cv2.INTER_NEAREST) for t in (a, b)]
        t = np.full((150, 272, 3), 32, np.uint8); t[16:148, 2:134], t[16:148, 138:270] = pair
        cv2.putText(t, '%d: %d, %d  %.4f' % (i + 1, s['y'], 9503 - s['x'], s['change']), (3, 12), 0, .38, (230,) * 3, 1, cv2.LINE_AA); tiles.append(t)
    while len(tiles) % 5: tiles.append(np.full((150, 272, 3), 32, np.uint8))      # noqa: E701
    im = np.vstack([np.hstack(tiles[k:k + 5]) for k in range(0, len(tiles), 5)])
    cv2.imwrite('crops/%s-hits-all.jpg' % animal, im[:, :, ::-1], [cv2.IMWRITE_JPEG_QUALITY, 93]); print(animal, im.shape)
