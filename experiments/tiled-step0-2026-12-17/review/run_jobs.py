"""Run review jobs one after another (4 threads), each job's printed lines kept in results/<job>.log.

    python -I run_jobs.py <job> [<job> ...]
"""
import os
import pathlib
import subprocess
import sys

here = pathlib.Path(__file__).parent
env = dict(os.environ, OMP_NUM_THREADS='4', OPENBLAS_NUM_THREADS='4', MKL_NUM_THREADS='4')
for job in sys.argv[1:]:
    with open(here / 'results' / (job + '.log'), 'w', encoding='utf-8') as log:
        rc = subprocess.run([sys.executable, '-I', str(here / 'review_detail.py'), str(here / 'jobs' / (job + '.json')),
                             str(here / 'results' / (job + '.json'))], stdout=log, stderr=subprocess.STDOUT,
                            env=env).returncode
    print(job, 'exit', rc, flush=True)
