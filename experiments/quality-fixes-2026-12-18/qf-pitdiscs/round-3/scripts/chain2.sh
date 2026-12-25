. ./env.sh
until grep -q finished ../log/y.txt; do sleep 4; done
F='"ev":[[2,2,8]],"worse":[0.5,1,0],"gate":[6,12]'
for x in beetle:131 scarab:182; do export WIN=${x%:*} NP=${x#*:}
echo "== $WIN placebo"; python forms.py Yp > /dev/null; bash post.sh $x Yp "Qp:{$F}"; rm ../run/$WIN/out/*-Yp.* ../run/$WIN/out/*-Qp.*
echo "== $WIN count"; python count.py Y0 Q1; python count.py Y3 Q3
echo "== $WIN hairs"; python -c "import hairs; hairs.tell(('v-Q1','v-Q3'))"
echo "== $WIN noise"; python noise3r.py Y0 Q1; python noise3r.py Y3 Q3
done; echo finished
