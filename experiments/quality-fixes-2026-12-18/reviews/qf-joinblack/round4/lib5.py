"""The fourth review of qf-joinblack: earlier shared parts pointed at round 4's finished arms. The author's arrays are read only."""
import sys; sys.path.insert(0,r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(6)
import os, pathlib, time, subprocess
sys.path[:0]=['G:/strehl-work/qf-review-joinblack/r4']
import lib4, lib3
from lib4 import *
R5=pathlib.Path('G:/strehl-work/qf-review-joinblack/r5'); FIN=pathlib.Path('G:/strehl-work/qf-joinblack/round4/fin'); lib3.A=R5/'fin' if os.environ.get('R5FIN') else FIN; lib4.R4=R5; lib4.GR=FIN; GR=FIN
ARMS=('today','rule','bounded','rule, no layer','bounded, no layer','today, no layer','room'); REF='today, no layer'
if os.environ.get('R5FIN'): ARMS=('today','rule','bounded','roomy','rule, no layer','bounded, no layer','roomy, no layer')
lib3.SLUG.clear(); lib3.SLUG.update({a:a.replace(', ','-').replace(' ','-') for a in ARMS}); lib4.ARMS=ARMS
SHOW={'today':'today','rule':'round 3','bounded':'round 4','rule, no layer':'round 3, no layer','bounded, no layer':'round 4, no layer'}
LOCK=pathlib.Path('C:/strehl-scratch/impl/locks')
def room():
    s=subprocess.run(['powershell','-NoProfile','-ExecutionPolicy','Bypass','-File','C:/strehl-scratch/impl/root/mem.ps1'],capture_output=True,text=True).stdout; return [float(p.split('=')[1]) for p in s.split()[:2]]
class Card:
    """One ticket; runs when it is among the three oldest, 14 GB are free, and a slot folder can be made."""
    def __init__(s,word): s.word=word
    def __enter__(s):
        t=LOCK/'queue'/(time.strftime('%Y%m%dT%H%M%SZ',time.gmtime())+'-qf-review-joinblack-%d.txt'%os.getpid()); t.write_text('qf-review-joinblack '+s.word); print('ticket',t.name,flush=True)
        try:
            while True:
                if t.name in sorted(p.name for p in (LOCK/'queue').glob('*.txt'))[:3] and not (LOCK/'quiet.flag').exists() and min(room())>=14:
                    for k in ('gpu.lock','gpu2.lock','gpu3.lock'):
                        try: (LOCK/k).mkdir(); s.at=LOCK/k; break
                        except FileExistsError: s.at=None
                    if s.at: break
                time.sleep(3)
        finally: s.ticket=t
        (s.at/'owner.txt').write_text('qf-review-joinblack %s pid %d %s\n'%(s.word,os.getpid(),time.strftime('%Y-%m-%d %H:%M:%S'))); print('slot',s.at.name,time.strftime('%H:%M'),flush=True); return s
    def __exit__(s,*a): import shutil; s.ticket.unlink(missing_ok=True); shutil.rmtree(s.at)
