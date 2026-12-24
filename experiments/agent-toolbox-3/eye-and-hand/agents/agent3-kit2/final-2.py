"""The shield alone, nearer: worked from the full resolution.  python final-2.py"""
import os
import final

if __name__ == '__main__':
    q = final.make(box=(800, 1100, 5100, 3560), k=1, show=dict(top=1.5, ends=1.2, dusk=(4080, 4760)))
    q.plate(os.path.join(final.HERE, 'final-2.png'), 3000, box=(985, 1270, 4760, 3150), turn=.5)
