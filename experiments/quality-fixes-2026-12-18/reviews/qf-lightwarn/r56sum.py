import json,sys
for f in sys.argv[1:]:
    d=json.load(open(f)); print('==',f.split('qf-review-lightwarn')[-1].strip('\\/'),'old build',d['old'],'cut after plane',d['cut_plane'],'run unchanged',d['run_unchanged'])
    for k,v in d.items():
        if not isinstance(v,dict): continue
        if 'polls' in v:
            l=v['polls'][-1] if v['polls'] else None
            print('%-28s launch %s before %d(%d) after %d(%d) last %s shutdown %s'%(k,v['launch'][0],v['journal_before']['lines'],v['journal_before']['with_light'],v['journal_after']['lines'],v['journal_after']['with_light'],l,v['shutdown'][0]))
        elif 'master_sha256' in v: print('%-18s exit %s master %s %s'%(k,v['exit'],v['master_sha256'][:16],v['light_lines']))
        else: print('%-24s exit %s before %d(%d) after %d(%d) %s'%(k,v['exit'],v['journal_before']['lines'],v['journal_before']['with_light'],v['journal_after']['lines'],v['journal_after']['with_light'],[x for x in v['light_lines'] if 'report only' not in x]))
