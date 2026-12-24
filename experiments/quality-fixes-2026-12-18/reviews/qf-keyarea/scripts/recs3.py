from recs import *
b=copy.deepcopy(base['p4']); b['spatial']=[]; b['backdrop']=None; b['ground_key_seeded']=False; b['global'].update(exposure=1.0)
INS=[(690,140),(780,170),(870,220),(930,280),(965,370),(965,450),(930,520),(860,590),(760,650),(690,680),(700,560),(665,420),(695,300)]
CAR=[(690,110),(800,130),(900,190),(1000,260),(1060,380),(1030,520),(930,620),(800,700),(680,710),(695,560),(660,420),(690,280)]
put('stern-none',b,[('inside',None,INS)],1.0); put('stern-keep',b,[('inside','keep',INS)],1.0); put('stern-careless',b,[('careless','keep',CAR)],1.0)
o=copy.deepcopy(b); o['ground_key_seeded']=True; put('stern-off',o,[('inside',None,INS)],1.0)
