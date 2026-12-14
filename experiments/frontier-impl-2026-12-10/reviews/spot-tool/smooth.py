"""Review of lane spot-tool: scripts/check-smoothness.py, unchanged, with one addition: every desktop it
starts through the control helper's `screenshot` gets a dead-end scratch `--capture-settings` file, so no
instance can read the owner's capture settings.

usage: python -I smooth.py CAPTURE_SETTINGS.json <check-smoothness arguments...>
"""
import importlib.util
import subprocess
import sys
from pathlib import Path

HARNESS = Path(r"C:\strehl-scratch\impl\wt\review-spot\scripts\check-smoothness.py")


def main():
    settings = str(Path(sys.argv[1]).resolve(strict=True))
    real_run = subprocess.run

    def run(command, *args, **kwargs):
        if isinstance(command, list) and "screenshot" in command and "--capture-settings" not in command:
            at = command.index("screenshot") + 1
            command[at:at] = ["--capture-settings", settings]  # in place: the receipt records it
        return real_run(command, *args, **kwargs)

    subprocess.run = run
    sys.path.insert(0, str(HARNESS.parent))
    spec = importlib.util.spec_from_file_location("check_smoothness", HARNESS)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    raise SystemExit(module.main(sys.argv[2:]))


if __name__ == "__main__":
    main()
