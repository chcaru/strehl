A=("cap2=room(cap(2),24)" "cap4=room(cap(4),24)" "cap1s2=room(cap(1,2),24)" "cap2s2=room(cap(2,2),24)" "cap4s2=room(cap(4,2),24)" "cap1s3=room(cap(1,3),24)")
N="cap1 cap2 cap4 cap1s2 cap2s2 cap4s2 cap1s3"
for s in scarab dragonfly beetle; do
  python -B sim.py $s "${A[@]}"
  python -B tops.py $s room24 $N
  python -B look.py $s room24 $N
done
