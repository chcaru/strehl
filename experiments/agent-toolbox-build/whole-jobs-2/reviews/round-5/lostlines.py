"""Which lines of main's newest side are not in the merged head: for each file that both sides changed"""
import subprocess, sys, collections
g=lambda *a: subprocess.run(['git','-C',sys.argv[1],*a],capture_output=True,text=True,encoding='utf-8',errors='replace').stdout
head, new, old, mine = 'fd4a0055c', '13036c7eb', g('merge-base','87dcf5863','13036c7eb').strip(), '87dcf5863'
print('old main', old[:9])
both = set(g('diff','--name-only',old,new).split()) & set(g('diff','--name-only',old,head).split())
C = lambda r,f: collections.Counter(l.strip() for l in g('show',f'{r}:{f}').splitlines())
for f in sorted(both):
    lost = C(new,f) - C(head,f); brought = C(new,f) - C(old,f)
    bad = [(l,n) for l,n in lost.items() if l in brought and l]
    if bad: print('==',f); [print('   ',n,l[:220]) for l,n in bad]
print(len(both),'files')
