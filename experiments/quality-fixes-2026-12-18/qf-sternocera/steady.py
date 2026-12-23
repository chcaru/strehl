import sys,time
sys.path.insert(0,'.')
import jav
t=float(sys.argv[1])
for i in range(6):
    while time.time()<t+180+60*i: jav.beat(); time.sleep(2)
    jav.shots('steady','36231','1048586')
