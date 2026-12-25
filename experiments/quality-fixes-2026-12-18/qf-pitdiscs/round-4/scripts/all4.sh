. ./env.sh; bash nb4.sh scarab 182 4 > ../log/f-scarab.txt 2>&1
python glinthair_edit.py; bash nb4.sh glinthair 182 4 > ../log/f-glinthair.txt 2>&1; rm -f ../store/glinthair/planes.bin
rm -f ../store/planted/whole.f32 ../store/planted/window.json ../store/planted/window.sha256; rmdir ../store/planted; python edit.py plant | tail -1; bash nb4.sh planted 131 2 > ../log/f-planted.txt 2>&1; rm -f ../store/planted/planes.bin
bash nb4.sh beetle 131 2 > ../log/f-beetle.txt 2>&1
bash nb4.sh dragonfly 151 1 > ../log/f-dragonfly.txt 2>&1; echo finished
