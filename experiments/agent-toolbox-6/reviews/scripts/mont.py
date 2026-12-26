import glob
from PIL import Image
n=['02-it-has-eyes-again','05-any-crumb-of-it','06-one-stroke','08-unstirred','11-only-while-it-moves']
S=Image.new('RGB',(5*395,844+850))
for i,x in enumerate(n):
    S.paste(Image.open(f'pages/{x}-390-gl-2.png'),(i*395,0)); S.paste(Image.open(f'pages/{x}-390-gl-14.png'),(i*395,850))
S.save('frames/pages-phone.png')
S=Image.new('RGB',(3*645,2*410))
for i,x in enumerate(n):
    S.paste(Image.open(f'pages/{x}-1280-gl-6.png').resize((640,400)),((i%3)*645,(i//3)*410))
S.save('frames/pages-desk.png')
S=Image.new('RGB',(4*395,844))
for i,x in enumerate(['02-it-has-eyes-again-390-nogl','05-any-crumb-of-it-390-nogl','02-it-has-eyes-again-390-nojs','08-unstirred-390-nojs']):
    S.paste(Image.open(f'pages/{x}-1.5.png'),(i*395,0))
S.save('frames/pages-bad.png')
