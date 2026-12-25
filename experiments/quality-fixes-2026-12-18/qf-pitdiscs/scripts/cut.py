import bench, replay as r
w=r.window()
for n,(a,b) in {'P1':((4890,3580),(5010,3580)),'P2':((4527,3810),(4647,3810))}.items():
    c=bench.along(w.planes,[a,b]); f=r.G/f'out/{n}-cut.png'; f.unlink(missing_ok=True); c.save(f,stops=2); print(n,c,'surface',list(c.sharp[::10]))
