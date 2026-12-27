import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(1.5)
sys.path.insert(0, r'C:\strehl-scratch\impl\wt\qf-review-glintnet\scripts')
import subprocess, glob, re
from bench import render
T=['twelve_planes_fold_bit_identically','two_accumulators_fold_two_half_stacks','the_device_finish_is_finish_with_report','relative_evidence_folds_and_finishes_bit_identically','relative_evidence_with_a_contrast_floor_is_bit_identical']
for who in sys.argv[1:]:
    exe=glob.glob(f'target-{who}/debug/deps/fold-*.exe')[0]
    for t in T:
        with render.held('review glintnet card test',need=14): p=subprocess.run([exe,'--ignored','--exact',t],capture_output=True,text=True,errors='replace',cwd=r'C:\strehl-scratch\impl\wt\qf-review-glintnet\crates\strehl-gpu')
        o=p.stdout+p.stderr; print(who,t,'exit',p.returncode,'|',*re.findall(r'test result:[^;]*; [^;]*;',o),'|',*[l[:170] for l in o.splitlines() if 'Whole' in l or 'differs' in l][:2],flush=True)
