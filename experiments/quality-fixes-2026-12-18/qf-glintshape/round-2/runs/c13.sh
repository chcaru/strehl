. ./env.sh; O=/g/strehl-work/qf-glintshape
python blindp.py; echo sheet
python pair.py make dragonfly "P=form='P'"
python after.py dragonfly P:lowpass:4:PL
bash judged2.sh dragonfly T R P PL p4; bash tell.sh dragonfly T R P PL p4| grep -v "^(\|new:\|carried" | cut -c1-330; echo all told
