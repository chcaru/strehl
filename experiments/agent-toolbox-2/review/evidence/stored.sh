F=C:/strehl-scratch/impl/qf-review-finewinners/dump; H=C:/strehl-scratch/impl/qf-review-haze/b/dump
while read c d r w h; do python -B run.py G:/strehl-work/tb2-review-evidence/out/stored/$c.log G:/strehl-work/tb2-review-evidence/target/release/stored.exe $d $r $w $h G:/strehl-work/tb2-review-evidence/out/stored/$c today,floor,haze; done <<L
weevil0 $F/weevil 0 896 896
ggs0 $H/ggs 0 896 896
close0 $F/close 0 896 896
jav0 C:/strehl-scratch/impl/qf-haze/dump 0 1280 1376
dfly0 $H/dfly 0 1408 1408
L
