"""Second review: generate the lane's repaired plant (plant2.py, imported unchanged) plus second realisations.

    python -I r2-gen.py <lane matched-fusion dir> <out dir> <variant> [...]

Variants are plant2.py's, plus '<variant>2': the same scene and depth with its own noise, placement errors,
flux wander and sub-pixel phases (plant2 seeds the random draws from the variant's name), so that each arm
can be folded twice with independent noise (fold.md criterion 0's score, and noise at matched transfer).
"""
import pathlib
import sys

sys.path.insert(0, sys.argv[1])
import plant2  # noqa: E402

out = pathlib.Path(sys.argv[2])
for name in sys.argv[3:]:
    if name.endswith('2') and name[:-1] in plant2.VARIANTS:
        plant2.VARIANTS[name] = plant2.VARIANTS[name[:-1]]
    plant2.gen(out, name)
