"""Runs true-look.rs (built as an example of strehl-edit) on the Sternocera's default master.
    python -B run.py script true-look true-look.py"""
import subprocess
subprocess.run(['G:/strehl-work/tb3-review-engine/target/release/examples/true-look.exe',
                'C:/strehl-scratch/impl/qf-sternocera/stage-c/out/A/master.tiff'], check=True)
