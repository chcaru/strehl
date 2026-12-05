import json
from pathlib import Path

RUNS = Path(r"C:\Users\chris\Pictures\Strehl")
SCARAB = str(RUNS / "strehl-1796271674418-97020-0")
WEEVIL = str(RUNS / "strehl-1795477911678-55588-0")

shots = []


def add(name, args, **extra):
    shots.append({"name": name, "args": args, **extra})


BIG = "2048x1152"
HUGE = "2560x1440"
add("10-library-2048", ["--route", "library"], size=BIG)
add("10-subject-weevil-2048", ["--route", "subject:glitter-weevil"], size=BIG)
add("10-capture-plan-calibrated-2048", ["--route", "capture", "--capture-fixture", "plan+calibrated"], size=BIG)
add("10-capture-flight-2048", ["--route", "capture", "--capture-fixture", "flight"], size=BIG)
add("10-capture-flight-done-2048", ["--route", "capture", "--capture-fixture", "flight+done"], size=BIG)
add("10-capture-glance-2560", ["--route", "capture", "--capture-fixture", "glance"], size=HUGE)
add("10-stack-scarab-2048", ["--open-run", SCARAB, "--route", "stack"], size=BIG)
add("10-stack-scarab-2560", ["--open-run", SCARAB, "--route", "stack"], size=HUGE)
add("10-stack-scarab-hold-2560", ["--open-run", SCARAB, "--route", "stack", "--plane-hold", "91"], size=HUGE)
add("10-develop-scarab-2048", ["--open-run", SCARAB, "--route", "develop"], size=BIG)
add("10-export-weevil-2048", ["--open-run", WEEVIL, "--route", "export"], size=BIG)

# Hover probes at 1680x1050 (normalized window coordinates)
CAL = ["--route", "capture", "--capture-fixture", "plan+calibrated"]
add("11-capture-hover-rail", CAL + ["--screenshot-hover", "0.40,0.925"])
add("11-capture-hover-step-row", CAL + ["--screenshot-hover", "0.87,0.612"])
add("11-capture-hover-preflight", CAL + ["--screenshot-hover", "0.11,0.057"])
add("11-capture-hover-ready", CAL + ["--screenshot-hover", "0.62,0.057"])
add("11-capture-hover-canvas", CAL + ["--screenshot-hover", "0.37,0.45"])
add("11-capture-hover-start", CAL + ["--screenshot-hover", "0.83,0.955"])
add("11-capture-hover-needs", CAL + ["--screenshot-hover", "0.95,0.916"])
FL = ["--route", "capture", "--capture-fixture", "flight"]
add("11-flight-hover-feed", FL + ["--screenshot-hover", "0.60,0.285"])
add("11-flight-hover-chips", FL + ["--screenshot-hover", "0.60,0.216"])
add("11-flight-hover-strip", FL + ["--screenshot-hover", "0.20,0.826"])
add("11-flight-hover-rail", FL + ["--screenshot-hover", "0.30,0.935"])
add("11-flight-hover-worth", FL + ["--screenshot-hover", "0.968,0.065"])
add("11-flight-hover-topbar", FL + ["--screenshot-hover", "0.81,0.019"])
ST = ["--open-run", SCARAB, "--route", "stack"]
add("11-stack-hover-station-mark", ST + ["--screenshot-hover", "0.585,0.019"])
add("11-stack-hover-highlight-check", ST + ["--screenshot-hover", "0.833,0.47"])
add("11-stack-hover-count", ST + ["--screenshot-hover", "0.80,0.115"])
add("11-stack-hover-render-again", ST + ["--screenshot-hover", "0.869,0.952"])
add("11-stack-hover-status", ST + ["--screenshot-hover", "0.86,0.988"])
DV = ["--open-run", WEEVIL, "--route", "develop"]
add("11-develop-hover-histogram", DV + ["--screenshot-hover", "0.87,0.15"])
add("11-develop-hover-slider", DV + ["--screenshot-hover", "0.806,0.452"])
add("11-develop-hover-look", DV + ["--screenshot-hover", "0.93,0.25"])
add("11-develop-hover-photo", DV + ["--screenshot-hover", "0.40,0.50"])
EX = ["--open-run", WEEVIL, "--route", "export"]
add("11-export-hover-row", EX + ["--screenshot-hover", "0.40,0.90"])
add("11-export-hover-effort", EX + ["--screenshot-hover", "0.87,0.205"])
add("11-library-hover-needs", ["--route", "library", "--screenshot-hover", "0.04,0.21"])
add("11-subject-hover-signature", ["--route", "subject:glitter-weevil", "--screenshot-hover", "0.68,0.15"])
add("11-subject-hover-journal", ["--route", "subject:glitter-weevil", "--screenshot-hover", "0.55,0.746"])

Path(__file__).with_name("batch2.json").write_text(json.dumps(shots, indent=1), encoding="utf-8")
print(len(shots))
