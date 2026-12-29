"""The two pictures for the owner: a place at 3:1, the sharp shot, before and after, all through the finish of the green scarab.

    python -B owner.py glint | hair -> for-the-owner/NAME.png

The hair is mended in small places along it and not in one circle: a circle takes the body beside it too, which is sharp at another depth."""
from setup import *                                                             # noqa: F403
import cv2
from bench import stack, through

FACE, SIDE, TIMES, GAP = cv2.FONT_HERSHEY_DUPLEX, 150, 3, 12


UNDER = 'The mended part lacks two later steps of the finish (the glint layer and the sharpening), so it differs a little beside the mend too.'


def picture(name, title, w, at, places):
    t = through('green-scarab-a2', on=stack(os.environ.get('NEAR_MASTER', 'G:/strehl-work/qf-pitcard/whole/scarab-unset/master.tiff')))
    with card(name):
        a = fold(w, inside=places, filled_by=w.build)
    p = a.near[0]                                       # no finish.json lies in these two windows, so the merge is laid in bare, and UNDER says so
    print(*a.near, sep='\n')
    sides = {'The sharp single shot': t.lay((w, int(p.best)), bare=True), 'The finished picture today': t, 'With this place mended': t.lay((w, a, places), bare=True)}
    wide = 3 * SIDE * TIMES + 2 * GAP
    page = np.full((SIDE * TIMES + 128, wide, 3), 18, np.uint8)
    cv2.putText(page, title, (4, 34), FACE, .9, (235, 235, 235), 1, cv2.LINE_AA)
    for n, (words, v) in enumerate(sides.items()):
        x = n * (SIDE * TIMES + GAP)
        cv2.putText(page, words, (x + 4, 78), FACE, .72, (120, 200, 255), 1, cv2.LINE_AA)
        page[96:96 + SIDE * TIMES, x:x + SIDE * TIMES] = (v.at(*at, SIDE) // 257).astype(np.uint8)[..., ::-1].repeat(TIMES, 0).repeat(TIMES, 1)
    cv2.putText(page, UNDER, (4, page.shape[0] - 10), FACE, .55, (200, 200, 200), 1, cv2.LINE_AA)
    out = G / 'for-the-owner' / f'{name}.png'
    out.parent.mkdir(exist_ok=True)
    out.write_bytes(cv2.imencode('.png', page)[1])
    print(out, page.shape)


if __name__ == '__main__':
    if sys.argv[1] == 'glint':
        picture('torn-glint-2', 'Green scarab: a glint that the merge tore, 3 times enlarged', window(KEPT / SCARAB[0], at=(4137, 4517), size=400),
                (4137, 4517), [(4137, 4517, 40)])
    else:
        picture('lost-hair-2', 'Green scarab: half of a hair that the merge lost, 3 times enlarged', window(KEPT / SCARAB[1], at=(1712, 3474), size=400),
                (1712, 3474), [(1694, 3456, 11, 87), (1704, 3466, 11, 87), (1714, 3476, 11, 87), (1723, 3485, 11, 87), (1731, 3493, 8, 87)])
