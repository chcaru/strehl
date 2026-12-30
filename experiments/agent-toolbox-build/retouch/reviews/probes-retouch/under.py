"""Runs a script under the hard memory guard: python -B under.py SCRIPT [words]."""
import os
import runpy
import sys

sys.path.insert(0, os.environ['GUARD'])
import memguard                                         # noqa: E402
memguard.limit(float(os.environ.get('REVIEW_GB', 2.5)))
sys.argv = sys.argv[1:]
sys.path[0] = os.path.dirname(os.path.abspath(sys.argv[0]))
runpy.run_path(sys.argv[0], run_name='__main__')
