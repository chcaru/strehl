for s in dragonfly beetle scarab; do
  python -B sim.py $s "fine2=finest(2)" "roomfine2=room(finest(2),24)" "roomfine4=room(finest(4),24)"
  python -B tops.py $s room24 cap2 fine2 roomfine2 roomfine4
  python -B look.py $s rule room24 cap2 fine2 roomfine2 roomfine4
done
