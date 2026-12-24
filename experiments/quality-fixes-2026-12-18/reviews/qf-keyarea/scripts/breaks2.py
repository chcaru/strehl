"""The five breaks that no test caught at the first look, against c3eb05257 in a scratch copy of its sources, with the whole suite of the crate,
and three new ones in the outline's guard.   python breaks2.py [name...]"""
import subprocess,sys,re,os
R='G:/strehl-work/qf-review-keyarea/head2/crates/'
E,U=('strehl-edit','--lib'),('strehl-ui','--bin','strehl-ui')
K='strehl-edit/src/key-areas.rs'
M=[
('ellipse-axes-swapped',K,'let slope = (q[0] / radius[0]).hypot(q[1] / radius[1])','let slope = (q[0] / radius[1]).hypot(q[1] / radius[0])',E),
('new-outline-without-its-kind',K,'    hash.update([kind]);\n','    let _ = kind;\n',E),
('new-mismatch-not-said',K,'                    lost.push((area.choice, region.name.clone()));\n','',E),
('ui-recovery-drops-areas','strehl-ui/src/edit-recovery.rs','let lost = key_areas::load_key_areas(&entry.path(), &mut record.recipe)?;','let lost = key_areas::load_key_areas(&entry.path(), &mut record.recipe.clone())?;',U),
('ui-duplicate-drops-choice','strehl-ui/src/app-editing.rs','    recipe.set_key_choice(&id, key_choice);\n','    let _ = key_choice;\n',U),
('ui-queue-start-drops-areas','strehl-ui/src/edit-workspace.rs','    lost.extend(key_areas::load_key_areas(&edits, &mut recipe).unwrap_or_default());\n    Some(recipe)','    let _ = lost;\n    Some(recipe)',U),
('ui-repair-carry-drops-areas','strehl-ui/src/app-develop.rs','                    crate::edit_workspace::key_areas::write_new_key_areas(\n                        &sidecar,\n                        &strehl_edit::KeyAreasFile::of(&recipe),\n                    )?;\n','',U),
('new-lost-words-not-shown','strehl-ui/src/edit-key-areas.rs','            warnings.extend(give(file, recipe));','            let _ = give(file, recipe);',U),
]
def cargo(*x): return subprocess.run(['C:/Program Files/Git/bin/bash.exe','/c/strehl-scratch/impl/qf-review-keyarea/cargo-head2.sh','test','--locked','-p',*x],capture_output=True,text=True,encoding='utf8',errors='replace')
def suite(name,crate,target):
    from lock import held
    r0=cargo(crate,*target,'--no-run')
    if r0.returncode: print(name,'does not compile',(r0.stdout+r0.stderr)[-900:],flush=True); return
    with held('tests '+name): r=cargo(crate,*target,'--','--test-threads','6')
    o=r0.stdout+r0.stderr+r.stdout+r.stderr
    failed=sorted(set(re.findall(r'^test (\S+) \.\.\. FAILED',o,re.M))|set(re.findall(r'^    (\S+::\S+)$',o,re.M))); res=re.findall(r'^test result: .*?;.*?;',o,re.M)
    print(name,'| exit',r.returncode,'| compiled','Compiling '+crate in o,'|',[x.split('::')[-1] for x in failed],res,'' if failed or r.returncode==0 else o[-800:],flush=True)
want=sys.argv[1:]
if not want or 'unbroken' in want: suite('unbroken edit',*(E[0],E[1:])); suite('unbroken ui',*(U[0],U[1:]))
for name,f,old,new,(crate,*target) in M:
    if want and name not in want: continue
    p=R+f; raw=open(p,'rb').read(); s=raw.decode().replace('\r\n','\n'); crlf=b'\r\n' in raw
    assert s.count(old)==1,(name,s.count(old)); t=s.replace(old,new)
    try:
        open(p,'w',encoding='utf8',newline='\r\n' if crlf else '\n').write(t); suite(name,crate,target)
    finally: open(p,'wb').write(raw); os.utime(p)
