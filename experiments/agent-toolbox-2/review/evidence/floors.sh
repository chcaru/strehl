# Three rules called "contrast floor", with all seven levels and with the lost one.   sh floors.sh
D=C:/strehl-scratch/impl; F=$D/qf-review-finewinners/dump; H=$D/qf-review-haze/b/dump
X=G:/strehl-work/tb2-review-evidence/target/release/more.exe; O=G:/strehl-work/tb2-review-evidence/out
mkdir -p $O/lost $O/seven
while read c d r w h; do
  python -B run.py $O/seven/$c.log $X $d $r $w $h $O/seven/$c today,floor,floor03,floorpool
  [ "$w" = 896 ] && LOST=1 python -B run.py $O/lost/$c.log $X $d $r $w $h $O/lost/$c today,floor,floor03,floorpool
done <<L
weevil0 $F/weevil 0 896 896
ggs0 $H/ggs 0 896 896
close0 $F/close 0 896 896
jav0 $D/qf-haze/dump 0 1280 1376
dfly0 $H/dfly 0 1408 1408
L
