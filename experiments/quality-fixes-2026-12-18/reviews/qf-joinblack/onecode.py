"""The byte check's own failing input: one code of one long shot of the made stack is raised by 40, both folds, and put back."""
from madestack import *
f=pathlib.Path('G:/strehl-work/qf-review-joinblack/mine'); p=f/'made'/'shot-0041.ARW'; was=p.read_bytes(); new=sys.argv[1]
a=render(new,f,'auto',STREHL_HIGHLIGHT_EDGE='long')
b=bytearray(was); at=1024+2*((MARGIN+300)*(W+2*MARGIN)+MARGIN+200); v=int.from_bytes(b[at:at+2],'little')+40; b[at:at+2]=v.to_bytes(2,'little'); p.write_bytes(bytes(b))
try: c=render(new,f,'auto',STREHL_HIGHLIGHT_EDGE='long')
finally: p.write_bytes(was)
print('one code raised by 40 in one of 96 shots: master', 'EQUAL' if a[0][1]==c[0][1] else 'DIFFERENT', int((a[1]!=c[1]).sum()),'values apart')
