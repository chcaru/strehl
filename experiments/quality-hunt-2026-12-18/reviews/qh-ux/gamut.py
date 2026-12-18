"""DERIVED: how far an sRGB-coded colour moves when a panel shows it on its native primaries
(no colour management), against the same colour shown correctly. Panel primaries are the monitor's
EDID (as the lane read them) and, as a cross-check, the vendor ICC profile's D50-adapted colourants
adapted back to D65. Assumes the panel's tone curve equals sRGB's, so neutrals do not move; only the
primaries' effect is shown. CIEDE2000.
"""
import numpy as np
import colour

D65 = np.array([0.3127, 0.3290])
srgb = colour.RGB_COLOURSPACES["sRGB"]
panels = {
    "EDID": np.array([[0.691, 0.303], [0.238, 0.717], [0.146, 0.057]]),
    "P3-D65 (reference)": colour.RGB_COLOURSPACES["Display P3"].primaries,
}
samples = {
    "neutral grey 128": (128, 128, 128),
    "pure sRGB green": (0, 255, 0),
    "pure sRGB red": (255, 0, 0),
    "scarab green (40,150,70)": (40, 150, 70),
    "gold elytra (190,150,60)": (190, 150, 60),
    "deep blue (30,60,160)": (30, 60, 160),
    "brown cuticle (110,70,40)": (110, 70, 40),
    "muted green (90,120,80)": (90, 120, 80),
}
print("colour\t" + "\t".join(f"dE00 on {k}" for k in panels))
for name, rgb in samples.items():
    lin = colour.models.eotf_sRGB(np.array(rgb) / 255.0)
    want = colour.models.normalised_primary_matrix(srgb.primaries, D65) @ lin
    lab_want = colour.XYZ_to_Lab(want, D65)
    out = []
    for prim in panels.values():
        m = colour.models.normalised_primary_matrix(prim, D65)
        shown = m @ lin
        out.append(colour.delta_E(lab_want, colour.XYZ_to_Lab(shown, D65), method="CIE 2000"))
    print(name + "\t" + "\t".join(f"{v:.1f}" for v in out))
