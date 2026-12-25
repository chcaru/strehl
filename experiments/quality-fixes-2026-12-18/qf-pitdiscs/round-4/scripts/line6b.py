"""rev/line6.py as it stands, for any arm: its mask file named after the arm.   WIN python line6b.py <arm> ..."""
import sys, runpy; sys.path.insert(0,'rev'); a=sys.argv[1:]; sys.argv=['x']; import line6 as L; L.MASK.update({n:'m-'+n for n in a}); src=open('rev/line6.py').read().split("if __name__=='__main__':")[1]
sys.argv=['x']+a; import textwrap; exec(textwrap.dedent(src),L.__dict__)
