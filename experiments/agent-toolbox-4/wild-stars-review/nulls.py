"""python nulls.py A B FC : the phase of two captures at ONE aperture, taken at different times (T6's null): reads the greens of A and B"""
import sys; from phase import *
a,b=sys.argv[1:3]; A,B=Stack(a),Stack(b); judge(f'NULL {a} against {b}, one aperture, two rounds',tilepairs(A,B))
