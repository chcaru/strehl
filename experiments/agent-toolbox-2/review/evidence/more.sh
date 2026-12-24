# The extended probe over fifteen crops: five the synthesis used, ten it did not.   sh more.sh
D=C:/strehl-scratch/impl; F=$D/qf-review-finewinners/dump; H=$D/qf-review-haze/b/dump
X=G:/strehl-work/tb2-review-evidence/target/release/more.exe; O=G:/strehl-work/tb2-review-evidence/out/more
mkdir -p "$O"
one() { # name dump rect w h
  for r in today,floor,haze,halved,hazefloor own,low,even,beside,around,contrast; do
    python -B "$(dirname "$0")/run.py" "$O/$1-${r%%,*}.log" $X $2 $3 $4 $5 $O/$1 $r || echo "FAILED $1 $r"
  done
}
one close0 $F/close 0 896 896
one weevil0 $F/weevil 0 896 896
one ggs0 $H/ggs 0 896 896
one jav0 $D/qf-haze/dump 0 1280 1376
one dfly0 $H/dfly 0 1408 1408
one close1 $F/close 1 896 896
one close2 $F/close 2 896 896
one weevil1 $F/weevil 1 896 896
one ggs1 $H/ggs 1 896 896
one butter0 $F/butterfly 0 896 896
one butter1 $F/butterfly 1 896 896
one butter2 $F/butterfly 2 896 896
one gs0 $H/gs 0 896 1280
one gs1 $H/gs 1 768 768
one dfly1 $H/dfly 1 1040 1024
