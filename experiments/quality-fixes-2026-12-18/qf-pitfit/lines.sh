# lines.sh <window> <planes> | made: every line of the reviewer's on the engine's folds, by its scripts and the pit lane's, unchanged but for their folder's name (judge.sh first). One job of hold.py's.
cd /g/strehl-work/qf-pitfit/judge/py && . ./env.sh; L=C:/strehl-scratch/impl/wt/qf-pitfit/experiments/quality-fixes-2026-12-18/qf-pitfit
if [ $1 = made ]; then
  WIN=planted NP=131 python hairs9.py v-Q3 v-placebo; WIN=planted NP=131 python $L/madepits.py; WIN=glinthair NP=182 python glinthair.py v-Q3; exit; fi
export WIN=$1 NP=$2
bash lines4.sh $1 $2 v-Q3 v-placebo
[ $1 = dragonfly ] || python rev/line6.py Q3
[ $1 = dragonfly ] || python -c "import hairs; hairs.tell(('v-Q3','v-placebo'))"
[ $1 = scarab ] && python twelve.py
[ $1 = dragonfly ] || python $L/crops.py
exit 0
