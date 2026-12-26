import subprocess,re
A,B='e9fb5bd77','bcb71968d'
g=lambda *a: subprocess.run(['git',*a],capture_output=True,text=True,encoding='utf-8',errors='replace').stdout
base=g('merge-base',A,B).strip(); print('base',base[:9])
files=[f for f in g('diff','--name-only',base,B).splitlines() if f.endswith('.rs')]
def strip(t):
    # take out every item under #[cfg(test)] by counting braces, strings and comments left out roughly by rustfmt indentation
    L=t.splitlines(); out=[]; i=0
    while i<len(L):
        m=re.match(r'^(\s*)#\[cfg\((test|all\(test.*|any\(test.*)\)\]\s*$',L[i])
        if m:
            ind=m[1]; i+=1
            while re.match(r'\s*(#\[|//)',L[i]): i+=1
            if L[i].rstrip().endswith((';',',')) : i+=1; continue
            j=i
            while not re.match('^'+ind+r'[}\)];?,?\s*$',L[j]) and not L[j].rstrip().endswith(';') or (L[j].rstrip().endswith(';') and len(L[j])-len(L[j].lstrip())>len(ind)): j+=1
            i=j+1; continue
        out.append(L[i]); i+=1
    return out
import difflib
for f in files:
    if re.search(r'(-tests?|/tests?)\.rs$|/tests/|examples/|^experiments/',f) : kind='test/example by name'; 
    else: kind='src'
    a,b=strip(g('show',f'{base}:{f}')),strip(g('show',f'{B}:{f}'))
    d=[l for l in difflib.unified_diff(a,b,lineterm='',n=0) if l[0] in '+-' and l[:3] not in('+++','---')]
    if kind=='src': print(kind,f,'SAME outside cfg(test)' if not d else f'{len(d)} lines:'); [print('     ',x[:150]) for x in d[:14]]
