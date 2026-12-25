"""Every page's example as typed (bench run), then the numbers of the pages on the made stack."""
import sys, subprocess, os
T='C:/strehl-scratch/impl/wt/tb-review-s1b/scripts/bench'
from bench import render
with render.held("examples of seven pages on the made stack"):
  for n in sys.argv[1:] or ['by_size','replay','texture','foreign','noise_in','seam','blind']:
     p=subprocess.run([sys.executable,'-B',T,'run',n],capture_output=True,text=True,errors='replace'); print('=====',n,p.returncode); print(p.stdout[-2600:]); print(p.stderr[-900:],flush=True)
