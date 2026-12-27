"""Where the one-exposure render is laid over the cure: at glints that the cure has smeared, and nowhere else.

`rule(on, cure)` takes the same piece of both masters, upright, 1.0 = where the long exposure clips, and gives 0 to 1. It knows only the two
renders, reaches REACH px, and is the same in one piece or in strips that lie over each other by that much.

A glint: a px of `on` whose red, green or blue photosite holds over CLIP of what clips the long exposure. A smeared one: within NEAR px of it the two renders differ by over PART
in the root of the light, so in what an eye sees. From the px that are both, the mask grows only through px that are bright in one of the two (the
glint and the disc that the cure draws in its place) up to GROW px, takes a margin of EDGE px and a soft edge."""
import cv2
import numpy as np

# The master's colours to the camera's, each photosite's clip = 1: the camera's matrix of the finish times sRGB to XYZ, over the white's gains.
CAMERA = np.array([[.37995, .07835, .01125], [.09975, .68850, .07878], [.08078, .23315, .29859]], np.float32)
CLIP, NEAR, PART, LIT, GROW, EDGE, SOFT = .6, 5, .25, .06, 24, 3, 1.2
REACH = 48
disc = lambda r: (np.add.outer(np.arange(-r, r + 1) ** 2, np.arange(-r, r + 1) ** 2) <= (r + .3) ** 2).astype(np.uint8)      # OpenCV's own is another one turned
blur = lambda a, s: cv2.GaussianBlur(a, (0, 0), s)


def rule(on, cure, parts=False):
    root = lambda v: np.sqrt(np.clip(v, 0, 4))
    top = on.max(2); glint = (on @ CAMERA).max(2) > CLIP
    part = blur(np.abs(root(on) - root(cure)).max(2), 1.)
    seed = (part > PART) & (cv2.dilate(glint.astype(np.uint8), disc(NEAR)) > 0)
    two = np.ones((2, 2), np.uint8)                                             # pieces under 2 px drop out. The two anchors: else it moves by a px,
    seed = cv2.dilate(cv2.erode(seed.astype(np.uint8), two, anchor=(0, 0)), two, anchor=(1, 1))      # and a turned file has another mask
    way = ((np.maximum(top, cure.max(2)) > LIT) & (part > PART / 4)).astype(np.uint8)
    grown = seed.copy()
    for _ in range(GROW):
        grown = cv2.dilate(grown, np.ones((3, 3), np.uint8)) & (way | seed)
    hard = cv2.dilate(grown, disc(EDGE)).astype(np.float32)
    m = np.clip(blur(hard, SOFT), 0, 1)
    return (m, glint, part, seed) if parts else m


def mix(on, cure, m):
    return cure + (on - cure) * m[..., None]
