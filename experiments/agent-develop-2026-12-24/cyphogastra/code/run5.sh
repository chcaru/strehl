set -e
MASTER=floor5 python five.py
MASTER=floor5 python grade.py finished ../look/z/f5.tiff
MASTER=crossed5 python grade.py crossed2 ../look/z/x7.tiff
python mend.py ../look/z/f5.tiff ../look/z/x7.tiff ../look/z/mend5.tiff m/floor5/alpha.npy
