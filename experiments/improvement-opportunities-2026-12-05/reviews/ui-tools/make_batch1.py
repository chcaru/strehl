import json
from pathlib import Path

RUNS = Path(r"C:\Users\chris\Pictures\Strehl")
SCARAB = str(RUNS / "strehl-1796271674418-97020-0")
DRAGON = str(RUNS / "strehl-1795715293316-42828-0")
WEEVIL = str(RUNS / "strehl-1795477911678-55588-0")
BIG = str(RUNS / "strehl-1794131223145-68328-2")
OLD = str(RUNS / "strehl-1793781369068-68052-3")
FAILED = str(RUNS / "strehl-1795641052866-16852-2")
SLIDE = str(RUNS / "strehl-1795650207416-25060-0")

shots = []


def add(name, args, **extra):
    shots.append({"name": name, "args": args, **extra})


# Library and subject
add("01-library-list", ["--route", "library", "--overlay", "library-list"])
add("01-library-select", ["--route", "library", "--overlay", "library-select"])
add("01-library-menu", ["--route", "library", "--overlay", "library-menu"])
add("01-library-delete", ["--route", "library", "--overlay", "library-delete"])
add("01-library-new-subject", ["--route", "library", "--overlay", "library-new-subject"])
add("01-library-small", ["--route", "library"], size="1280x800")
add("01-library-min", ["--route", "library"], size="1060x720")
add("01-library-empty", ["--route", "library"], empty=True)
add("01-library-lightbox", ["--route", "library", "--theme", "lightbox"])
add("01-library-hover-card", ["--route", "library", "--screenshot-hover", "0.23,0.20"])
add("01-library-hover-legend", ["--route", "library", "--screenshot-hover", "0.38,0.073"])
add("01-library-hover-storage", ["--route", "library", "--screenshot-hover", "0.07,0.87"])
for key, subject in (("scarab", "green-scarab"), ("weevil", "glitter-weevil"), ("dragonfly", "dragonfly"),
                     ("test-slide", "test-slide"), ("harlequin", "harlequin-beetle"), ("bug-8", "bug-8")):
    add(f"01-subject-{key}", ["--route", f"subject:{subject}"])
add("01-subject-weevil-small", ["--route", "subject:glitter-weevil"], size="1280x800")
add("01-subject-weevil-menu", ["--route", "subject:glitter-weevil", "--overlay", "subject-menu"])
add("01-subject-weevil-lightbox", ["--route", "subject:glitter-weevil", "--theme", "lightbox"])

# Capture
add("02-capture-idle", ["--route", "capture"])
add("02-capture-idle-empty", ["--route", "capture"], empty=True)
for variant in ("plan", "plan+calibrating", "plan+survey", "plan+proof", "plan+rig", "plan+guide",
                "plan+schedule", "plan+lens-cover", "plan+lens-light", "plan+lens-glints",
                "plan+lens-still", "plan+unnamed", "plan+subjects", "plan+existing", "plan+taken",
                "flight", "flight+long", "flight+done", "flight+show", "flight+retakes",
                "flight+retakes-done", "glance"):
    add("02-capture-" + variant.replace("+", "-"), ["--route", "capture", "--capture-fixture", variant])
add("02-capture-plan-calibrated-small", ["--route", "capture", "--capture-fixture", "plan+calibrated"], size="1280x800")
add("02-capture-plan-calibrated-min", ["--route", "capture", "--capture-fixture", "plan+calibrated"], size="1060x720")
add("02-capture-plan-calibrated-lightbox", ["--route", "capture", "--capture-fixture", "plan+calibrated", "--theme", "lightbox"])
add("02-capture-flight-small", ["--route", "capture", "--capture-fixture", "flight"], size="1280x800")
add("02-capture-flight-lightbox", ["--route", "capture", "--capture-fixture", "flight", "--theme", "lightbox"])
add("02-capture-flight-instrument", ["--route", "capture", "--capture-fixture", "flight", "--theme", "instrument"])
add("02-capture-glance-small", ["--route", "capture", "--capture-fixture", "glance"], size="1280x800")
add("02-capture-flight-on-stack", ["--route", "stack", "--capture-fixture", "flight"])
add("02-capture-flight-on-library", ["--route", "library", "--capture-fixture", "flight"])

# Stack
add("03-stack-scarab-hold", ["--open-run", SCARAB, "--route", "stack", "--plane-hold", "91"])
add("03-stack-scarab-hover-photo", ["--open-run", SCARAB, "--route", "stack", "--screenshot-hover", "0.37,0.42"])
add("03-stack-scarab-hover-rail", ["--open-run", SCARAB, "--route", "stack", "--screenshot-hover", "0.37,0.862"])
add("03-stack-scarab-hover-film", ["--open-run", SCARAB, "--route", "stack", "--screenshot-hover", "0.37,0.93"])
add("03-stack-scarab-hover-check", ["--open-run", SCARAB, "--route", "stack", "--screenshot-hover", "0.833,0.314"])
add("03-stack-scarab-hover-rig", ["--open-run", SCARAB, "--route", "stack", "--screenshot-hover", "0.741,0.019"])
add("03-stack-scarab-hover-lens", ["--open-run", SCARAB, "--route", "stack", "--screenshot-hover", "0.128,0.057"])
add("03-engine-scarab", ["--open-run", SCARAB, "--route", "engine"])
add("03-stack-scarab-activity", ["--open-run", SCARAB, "--route", "stack", "--overlay", "activity"])
add("03-stack-scarab-agent", ["--open-run", SCARAB, "--route", "stack", "--overlay", "agent"])
add("03-stack-scarab-projects", ["--open-run", SCARAB, "--route", "stack", "--overlay", "projects"])
add("03-stack-scarab-palette", ["--open-run", SCARAB, "--route", "stack", "--overlay", "palette"])
add("03-stack-scarab-preferences", ["--open-run", SCARAB, "--route", "stack", "--overlay", "preferences"])
add("03-stack-scarab-small", ["--open-run", SCARAB, "--route", "stack"], size="1280x800")
add("03-stack-scarab-min", ["--open-run", SCARAB, "--route", "stack"], size="1060x720")
add("03-stack-scarab-lightbox", ["--open-run", SCARAB, "--route", "stack", "--theme", "lightbox"])
add("03-stack-dragonfly", ["--open-run", DRAGON, "--route", "stack"])
add("03-stack-weevil", ["--open-run", WEEVIL, "--route", "stack"])
add("03-stack-weevil-hold", ["--open-run", WEEVIL, "--route", "stack", "--plane-hold", "76"])
add("03-stack-big", ["--open-run", BIG, "--route", "stack"], timeout=240)
add("03-stack-old", ["--open-run", OLD, "--route", "stack"], timeout=240)
add("03-stack-failed", ["--open-run", FAILED, "--route", "stack"])
add("03-stack-slide", ["--open-run", SLIDE, "--route", "stack"])
add("03-stack-empty", ["--route", "stack"])

# Develop
add("04-develop-scarab", ["--open-run", SCARAB, "--route", "develop"])
add("04-develop-weevil", ["--open-run", WEEVIL, "--route", "develop"])
add("04-develop-weevil-brush", ["--open-run", WEEVIL, "--route", "develop", "--depth-brush"])
add("04-develop-weevil-split", ["--open-run", WEEVIL, "--route", "develop", "--develop-split", "0.5"])
add("04-develop-weevil-save", ["--open-run", WEEVIL, "--route", "develop", "--overlay", "develop-save-version"])
add("04-develop-weevil-100", ["--open-run", WEEVIL, "--route", "develop", "--photo-scale", "1"])
add("04-develop-weevil-small", ["--open-run", WEEVIL, "--route", "develop"], size="1280x800")
add("04-develop-weevil-lightbox", ["--open-run", WEEVIL, "--route", "develop", "--theme", "lightbox"])
add("04-develop-weevil-hover-tool", ["--open-run", WEEVIL, "--route", "develop", "--screenshot-hover", "0.012,0.20"])
add("04-develop-empty", ["--route", "develop"])

# Export
add("05-export-weevil", ["--open-run", WEEVIL, "--route", "export"])
add("05-export-weevil-hdr", ["--open-run", WEEVIL, "--route", "export", "--overlay", "export-hdr"])
add("05-export-weevil-result", ["--open-run", WEEVIL, "--route", "export", "--overlay", "export-result"])
add("05-export-weevil-words", ["--open-run", WEEVIL, "--route", "export", "--overlay", "export-words"])
add("05-export-weevil-small", ["--open-run", WEEVIL, "--route", "export"], size="1280x800")
add("05-export-scarab", ["--open-run", SCARAB, "--route", "export"])
add("05-export-empty", ["--route", "export"])

Path(__file__).with_name("batch1.json").write_text(json.dumps(shots, indent=1), encoding="utf-8")
print(len(shots))
