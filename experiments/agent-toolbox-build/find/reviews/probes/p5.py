import sys, os, tempfile, re
sys.path.insert(0, sys.argv[1] + '/scripts'); os.environ['BENCH_STORE'] = tempfile.mkdtemp(dir='G:/strehl-work/tb-review-find/tmp')
import bench; H = sys.modules['bench.help']
N = re.compile(r'^  (\w+) \(', re.M)
for q in ['how long will it take to put 180 photos together?', 'did the bug move while I was shooting?', 'bring out the detail in the dark underside without blowing out the shiny bits', 'did the insect move while i was shooting?', 'i made it worse, go back to how it was this morning', 'why is my computer fan so noisy', 'how long will it take to put 180 shots together', 'did the insect move while I was shooting?', 'this bit looks completely flat, is that real or did the software make it up?', 'make me an invitation card with the photo, the species name, the date and a small line at the bottom for where it was found', 'send the picture to the lady who owns the beetle']:
    t = H.search(q); print(q[:60], '|', 'NOTHING' if t.startswith(('Nothing', 'No call')) else 'nearest', '|', N.findall(t)[:5])
