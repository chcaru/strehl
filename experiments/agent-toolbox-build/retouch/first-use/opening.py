"""One fill of a finish taken out again: the merge's own light in its px, and nothing held there, in a copy of the run that `through` keeps. `lay` of the bench frees all fills or none, so this is written by hand."""
import hashlib
import json
import os
import shutil
import sys

import cv2
import numpy as np


def kept_run(lane, to):
    """What the rows before the last had given, kept by another lane under its store, copied so that nothing there is touched."""
    for one in (lane / 'through').iterdir():
        there = to / 'through' / one.name
        if not there.is_dir():
            there.mkdir(parents=True)
            for f in one.iterdir():
                shutil.copyfile(f, there / f.name)
            if not (there / 'held.npy').is_file():                              # which px the finish holds: under its older name, and by the rule of the day on which the final was made
                shutil.copyfile(there / 'drawn.npy', there / 'held.npy')


def opened(t, merge, at, folder, r=110):
    """(The run without the fill at `at`, the fill's px as a mask of the whole upright merge.) `merge`: the light of the merge, upright."""
    T = sys.modules['bench.through']
    folder.mkdir()
    for f in t._folder.iterdir():
        (shutil.copyfile if f.name in (T.HELD, t._told['light']) else os.link)(f, folder / f.name)
    light, held = (np.load(folder / n, mmap_mode='r+') for n in (t._told['light'], T.HELD))
    c = np.s_[at[1] - r:at[1] + r, at[0] - r:at[0] + r]
    off = np.asarray(held[c]) & T._laid_there(merge[c], light[c])
    n, which, box, _ = cv2.connectedComponentsWithStats(off.astype(np.uint8), connectivity=8)
    near = [np.hypot(*(np.argwhere(which == k) - r).T).min() for k in range(1, n)]
    k = 1 + int(np.argmin(near))
    whole = np.zeros(held.shape, bool)
    whole[c] = which == k
    print(f'the fill at {at}: {box[k, 4]} px, {box[k, 2]} x {box[k, 3]}, x from {box[k, 0] + at[0] - r}, y from {box[k, 1] + at[1] - r}; other held px in the square: {off.sum() - box[k, 4]}', flush=True)
    light[c] = np.where(whole[c][..., None], merge[c], light[c])
    held[c] &= ~whole[c]
    light.flush(), held.flush()
    return T.Through(t.finish, t.S, folder), whole


def differs(a, b):
    out = np.zeros(a.shape[:2], bool)
    for i in range(0, len(a), 512):
        out[i:i + 512] = (np.asarray(a[i:i + 512]) != b[i:i + 512]).any(-1)
    return out


def line_0(control, others, to):
    """The control against each of `others`, {name: picture}: px that differ. It ends the program where one does."""
    told = {k: int(differs(control, v).sum()) for k, v in others.items()} | {'of': control.shape[0] * control.shape[1]}
    print('LINE 0:', told, flush=True)
    if any(told[k] for k in others):
        (to / 'told.json').write_text(json.dumps({'line 0': told}, indent=1), 'utf-8')
        sys.exit('the control does not give the final: nothing more is made')
    return told


def place_and_reach(new, old, H, grow):
    """F, the px where the opened picture and the final differ, against the fill H: is H all in it, and does it end in A, H grown by `grow`?"""
    F = differs(new, old)
    i, j = np.nonzero(F)
    far = cv2.distanceTransform(np.uint8(~H), cv2.DIST_L2, 5)
    by, same = np.abs(new[i, j].astype(int) - old[i, j]).max(-1) / 257, np.uint8(H & ~F)
    most = int(cv2.connectedComponentsWithStats(same, connectivity=8)[2][1:, 4].max(initial=0))
    past = by[far[i, j] > grow]
    told = dict(H=int(H.sum()), F=len(i), F_over_one_step=int((by > 1).sum()), H_equal_in_both=int(same.sum()), most_of_these_that_touch=most, farthest_from_H=round(float(far[i, j].max()), 1),
                outside_A=len(past), outside_A_over_one_step=int((past > 1).sum()), most_steps_outside_A=round(float(past.max(initial=0)), 3))
    told |= dict(place_holds=bool(100 * same.sum() <= H.sum() and most < 9), reach_holds=not (past > 1).any())
    told['reach_holds'] = bool(told['reach_holds'])
    print('F against H and A:', told, flush=True)
    return told


def place(file, box, **whole):
    """What the checks read, cut from the whole pictures to one box [x, y, width, height] of the finished file: final, open, one and two, the sharp shots, 16 bits; hole; busy, px that a fill, a mend or a disc had changed."""
    x, y, w, h = box
    cut = {k: np.array(v[y:y + h, x:x + w]) for k, v in whole.items()}
    assert all(v.shape[:2] == (h, w) for v in cut.values()), {k: v.shape for k, v in cut.items()}
    np.savez(file, box=box, **cut)


def look(run, animal, t, merge, corner, to, word):
    """`word` 2 or 4: W, K grown by so many px. `word` all or none, the two controls: E is 1, or 0, in all of A, and the final, or O, must come out. W: the last row once more over the kept light, with the merge's in A outside E and the old fill's under E, mixed as light. `corner`: where the cut of place.npz begins in the upright merge. What is held stays held, so that no mend is laid over it."""
    import checks
    T, folder, out = sys.modules['bench.through'], to / f'mixed-{word}', to / f'W-{word}.npy'
    assert not out.exists(), 'W is made once'
    p = checks.Place(animal, to / 'place.npz')
    checks.same_masks(p)
    E = (np.full(p.H.shape, float(word == 'all'), np.float32) if word in ('all', 'none') else p.edge(int(word)))[..., None]
    folder.mkdir()
    for f in t._folder.iterdir():
        (shutil.copyfile if f.name == t._told['light'] else os.link)(f, folder / f.name)
    light, was = np.load(folder / t._told['light'], mmap_mode='r+'), np.load(t._folder / t._told['light'], mmap_mode='r')
    (x, y), (h, w) = corner, p.H.shape
    c = np.s_[y:y + h, x:x + w]
    light[c] = np.where(p.A[..., None], np.where(E > 0, merge[c] * (1 - E) + was[c] * E, merge[c]), was[c])
    light.flush()
    near = p.round(3) if p.lights and animal == 'scarab' else np.zeros_like(p.A)
    print('the light, outside A px off:', int((light[c] != was[c]).any(-1)[~p.A].sum()), '; within 3 px of the lights px that are not the merge\'s:', int((light[c] != merge[c]).any(-1)[near].sum()), flush=True)
    np.save(out, run(T.Through(t.finish, t.S, folder)))
    print(out.name, hashlib.sha256(out.read_bytes()).hexdigest(), flush=True)
