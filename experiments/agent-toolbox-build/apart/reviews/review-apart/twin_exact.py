"""Pdfium stretches a page to whole dots (2141.3 become 2142). Here it draws with the exact scale, by a matrix of its own, and the measure of H's twin is asked again.
Every view of H2, both pages' worth; the plate as it is; and a file 2 degrees off, which must fail."""
from common import *
import ctypes
import cv2
import pypdfium2
import pypdfium2.raw as raw

os.environ['BENCH_STORE'] = str(store())
pathlib.Path(os.environ['BENCH_STORE']).mkdir()
c = quiet(pages.begun, 'plate', 0, pages.GROUPS['plate'])[0]


def off(a, b):
    h, w = np.minimum(a.shape, b.shape)[:2]
    a, b = (cv2.GaussianBlur(np.asarray(v[:h, :w], np.float32), (0, 0), 1.5) for v in (a, b))
    return float((np.abs(a - b).max(2) > 24).mean())


def exact(page, dpi=300):
    k = dpi / 72
    w, h = (int(np.ceil(v * k)) for v in page.get_size())
    bitmap = pypdfium2.PdfBitmap.new_native(w, h, raw.FPDFBitmap_BGR)
    bitmap.fill_rect((255, 255, 255, 255), 0, 0, w, h)
    raw.FPDF_RenderPageBitmapWithMatrix(bitmap, page, ctypes.byref(raw.FS_MATRIX(k, 0, 0, k, 0, 0)), ctypes.byref(raw.FS_RECTF(0, 0, w, h)), raw.FPDF_ANNOT)
    return bitmap.to_numpy()[..., 2::-1].copy()


for view in ((0, 0), *pages.SUMS):
    c.apart, c.turn, c.tilt = int(view != (0, 0)), *view
    f = store().with_suffix('.pdf')
    quiet(c.write, f)
    ours = quiet(c.picture, 300)[0] / 257.
    doc = pypdfium2.PdfDocument(str(f))
    size = [v * 300 / 72 for v in doc[0].get_size()]
    fits, true = doc[0].render(scale=300 / 72).to_numpy()[..., 2::-1], exact(doc[0])
    doc.close()
    print(f'{view}: page {size[0]:.2f} x {size[1]:.2f} dots, ours {ours.shape[1]} x {ours.shape[0]}, Pdfium {fits.shape[1]} x {fits.shape[0]}: '
          f'stretched as render() does {off(ours, fits):.6f}, with the exact scale {off(ours, true):.6f}')
    if view != (0, 0):
        c.turn += 2
        print(f'     the exact one against our picture 2 degrees off: {off(quiet(c.picture, 300)[0] / 257., true):.6f}')
