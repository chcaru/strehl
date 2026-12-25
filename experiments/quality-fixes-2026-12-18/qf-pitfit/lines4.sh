# lines4.sh <window> <planes> | made: every line of the reviewer's on the engine's round 4 folds, round 3's beside them, by its scripts and the pit lane's (judge4.sh first). One job of hold.py's.
# Line 6: the place from the engine's mask, the noise from the pit lane's replay of the form of round 4 (noise4.sh); so r3 and hand differ from r4 there only in their place.
cd /g/strehl-work/qf-pitfit/judge/r4/py && . ./env.sh; L=C:/strehl-scratch/impl/wt/qf-pitfit/experiments/quality-fixes-2026-12-18/qf-pitfit
export FORM=v-r4 PLACEBO=v-p4; mkdir -p ../crops3
if [ $1 = made ]; then
  WIN=planted NP=131 python hairs9.py v-r3 v-r4 v-hand v-p4; WIN=planted NP=131 python $L/madepits.py; WIN=glinthair NP=182 python glinthair.py v-r3 v-r4 v-hand; exit; fi
export WIN=$1 NP=$2
bash lines4.sh $1 $2 v-r3 v-r4 v-hand v-p4
python line6b.py r4 r3 hand
[ $1 = dragonfly ] || python -c "import hairs; hairs.tell(('v-r3','v-r4','v-hand'))"
[ $1 = scarab ] && sed "s/'v-old3','v-Q3r4'/'v-r3','v-r4'/" twelve4.py > twelve4e.py && python twelve4e.py
[ $1 = dragonfly ] || python $L/crops4.py
exit 0
