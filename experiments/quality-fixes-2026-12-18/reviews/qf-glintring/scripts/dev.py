"""python dev.py <recipe> <master> <out.tif>  : the finished picture at full size for a normal screen, with candidate 26's program."""
import subprocess,sys
r,m,o=sys.argv[1:]
c=subprocess.run(['C:/strehl-scratch/impl/qf-c26/package/c26/strehl-cli.exe','develop',m,'--recipe','C:/strehl-scratch/impl/qf-review-glintring/recs/%s.json'%r,'--without-side-files','--color-space','srgb','--out',o,'--seed-ground-key'],creationflags=0x4000)
print(o,c.returncode); sys.exit(c.returncode)
