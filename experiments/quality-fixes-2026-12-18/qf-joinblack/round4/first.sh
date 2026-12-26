A=("cap1=room(cap(1),24)" "cap3=room(cap(.3),24)" "share03=room(share(.03),24)" "share1=room(share(.1),24)" "share3=room(share(.3),24)" "even=room(even,24)")
for s in scarab dragonfly beetle; do
  [ -e G:/strehl-work/qf-joinblack/round4/$s-room24.npy ] || python -B sim.py $s today=today rule=rule "room24=room(rule,24)"
  python -B sim.py $s "${A[@]}"
  python -B tops.py $s today rule room24 cap1 cap3 share03 share1 share3 even
  python -B look.py $s rule room24 cap1 cap3 share03 share1 share3 even
done
