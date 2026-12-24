The photograph is a focus stack of an insect: over a hundred frames, joined into one sharp picture.

- `master.npy`: 6336 x 9504 x 3, float32, scene-linear light, BT.709 primaries, 1.0 = the sensor's white. It has
  far more range than a screen shows, and values over 1 and under 0 occur. Open it with mmap_mode='r'.
- `depth.tif`: 2 pages of 396 x 594, one cell per 16 x 16 px. Page 0: the focus plane number of the surface, larger is
  nearer to you. Page 1: how strongly that plane stood out (0 to 50); in the empty ground it is about 1.

Python with numpy, scipy, OpenCV, Pillow and tifffile is there. The ground must come out as exact black.
