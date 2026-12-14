import json
SH = {"amount": 0.5, "radius_px": 0.8, "threshold": 0.016}
def s(fmt, cs, hdr, q, sp, long=None, flt="mitchell", sharpen=False, linear=False):
    d = {"format": fmt, "color_space": cs, "hdr": hdr, "quality": q, "speed": sp}
    if long: d["resize"] = {"long_edge": long, "filter": flt}
    if sharpen: d["sharpen"] = SH
    if linear: d["linear"] = True
    return d
ident = [
    ("r-avif-sdr-srgb", s("avif", "srgb", False, 90, 10, 2546)),
    ("r-avif-sdr-p3-sh", s("avif", "display_p3", False, 100, 10, 2546, sharpen=True)),
    ("r-avif-hdr-sh", s("avif", "rec2020", True, 100, 10, 2546, sharpen=True)),
    ("r-tiff-p3", s("tiff", "display_p3", False, 100, 10, 2546)),
    ("r-tiff-2020-linear", s("tiff", "rec2020", False, 100, 10, 2546, linear=True)),
    ("r-png-lanczos-sh", s("png", "srgb", False, 100, 10, 1188, flt="lanczos3", sharpen=True)),
    ("r-jpeg-sh", s("jpeg", "srgb", False, 90, 10, 2546, sharpen=True)),
]
full = [
    ("f-tiff-srgb", s("tiff", "srgb", False, 100, 10)),
    ("f-png-sh", s("png", "srgb", False, 100, 10, sharpen=True)),
    ("f-jpeg", s("jpeg", "display_p3", False, 90, 10)),
]
review = [
    ("s2546", s("png", "srgb", False, 100, 10, 2546)),
    ("s2546-sh", s("png", "srgb", False, 100, 10, 2546, sharpen=True)),
    ("h2546", s("avif", "rec2020", True, 100, 10, 2546)),
    ("web", s("avif", "rec2020", True, 100, 0, 2546, sharpen=True)),
    ("j2546-sh", s("jpeg", "srgb", False, 90, 10, 2546, sharpen=True)),
]
for name, jobs in (("ident", ident), ("full", full), ("review", review)):
    json.dump([{"name": n, "settings": st} for n, st in jobs], open(f"jobs/{name}.json", "w"), indent=1)
# Crop variants of the weevil's recipe (window and straightened), for the
# identity check of the two cropped geometries.
r = json.load(open("recipes/weevil.json"))
r["crop"] = {"min": [0.1, 0.12], "max": [0.9, 0.85]}
json.dump(r, open("recipes/weevil-window.json", "w"))
r["crop"] = {"min": [0.15, 0.15], "max": [0.85, 0.85], "angle_deg": 3.5}
json.dump(r, open("recipes/weevil-turned.json", "w"))
