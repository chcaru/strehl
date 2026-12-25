. ./env.sh; a="$*"; o=../log/all-$1.txt; : > $o
: ${WINS:=planted:131 beetle:131 scarab:182}; for w in $WINS; do W=${w%:*}; N=${w#*:}; if WIN=$W NP=$N python forms.py $a > ../log/all-$1.log 2>&1; then WIN=$W NP=$N bash tell.sh $a >> $o 2>&1; else tail -4 ../log/all-$1.log >> $o; break; fi; done; echo finished >> $o
