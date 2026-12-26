"""The film of the page: what a finger does to the plate. python film.py --page crumb.html --out folder

It opens the page in Edge without a window, moves a finger by a list of places and times, and takes frame after
frame. The finger is drawn as a thin ring. It needs playwright, Edge and the ffmpeg program. 1080 x 1920, 30 a second.
"""

import argparse, math, shutil, subprocess, sys
from pathlib import Path

FPS, W, H, END = 30, 360, 640, 22.4
# seconds, across and down in parts of the screen; None lifts the finger
MOVES = [
    [
        (0.7, 0.2, 0.84),
        (1.7, 0.2, 0.845),
        (2.6, 0.5, 0.62),
        (3.6, 0.8, 0.2),
        (4.0, 0.8, 0.19),
        (4.9, 0.28, 0.2),
        (5.3, 0.25, 0.22),
        (9.6, 0.25, 0.22),
    ],
    [(11.2, 0.52, 0.47), (11.36, 0.52, 0.47)],
]
CSS = (
    "position:fixed;left:0;top:0;width:46px;height:46px;margin:-23px;border:1px solid #fff;border-radius:50%;"
    "box-sizing:border-box;opacity:0;pointer-events:none;z-index:9"
)
PICK = """(big)=>{const g=[...B.g].filter(s=>s.o).sort((a,b)=>b.fit-a.fit),s=g[big?0:g.length-1],z=1-ZOOM*B.b,k=S/DP;
 return[((s.mid[0]+s.d[0])*z*k+innerWidth/2)/innerWidth,((s.mid[1]+s.d[1])*z*k+innerHeight/2)/innerHeight]}"""


def where(m, t):
    if not m[0][0] <= t < m[-1][0]:
        return None
    for (a, x, y), (b, u, v) in zip(m, m[1:]):
        if a <= t < b:
            q = (t - a) / (b - a)
            q = q * q * (3 - 2 * q)
            return x + (u - x) * q, y + (v - y) * q


if __name__ == "__main__":
    p = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    p.add_argument("--page", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--every", type=int, default=1)
    o = p.parse_args()
    page, out = Path(o.page).resolve(), Path(o.out)
    out.mkdir(parents=True, exist_ok=True)
    if not shutil.which("ffmpeg"):
        print("LACKS: it needs the ffmpeg program")
        sys.exit(3)
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("LACKS: it needs playwright and Edge")
        sys.exit(3)
    big, small = out / (page.stem + "-large.mp4"), out / (page.stem + ".mp4")
    code = [
        "-c:v",
        "libx264",
        "-preset",
        "slow",
        "-pix_fmt",
        "yuv420p",
        "-colorspace",
        "bt709",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-movflags",
        "+faststart",
    ]
    ff = subprocess.Popen(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-f",
            "image2pipe",
            "-r",
            str(FPS / o.every),
            "-c:v",
            "mjpeg",
            "-i",
            "-",
            "-vf",
            "scale=out_color_matrix=bt709:out_range=tv",
            *code,
            "-crf",
            "14",
            str(big),
        ],
        stdin=subprocess.PIPE,
    )
    with sync_playwright() as p:
        b = p.chromium.launch(
            channel="msedge", headless=True, args=["--use-angle=d3d11", "--enable-gpu"]
        )
        g = b.new_context(viewport=dict(width=W, height=H), device_scale_factor=3).new_page()
        g.on("pageerror", lambda e: print("ERROR", e))
        g.goto(page.as_uri() + "?hand=1")
        g.wait_for_function("ready==1&&!!window.film")
        g.evaluate(
            """css=>{hush();say.remove();idle=-99;const r=document.createElement('i');r.id='ring';r.style=css;document.body.append(r);
         window.put=(x,y,on)=>{const e={clientX:x*innerWidth,clientY:y*innerHeight};if(on>0&&!hand)down(...at(e));if(on>0)[hand.x,hand.y]=at(e);
          if(on<=0&&hand){up();idle=-99}if(on>-1)r.style.transform=`translate(${e.clientX}px,${e.clientY}px) scale(${on?1:1.35})`;
          r.style.opacity=on>0?.9:on==0?.4:Math.max(0,r.style.opacity-.12)}}""",
            CSS,
        )
        moves = [list(m) for m in MOVES]
        for i in range(round(END * FPS)):
            t = i / FPS
            if i == round(13.6 * FPS):  # the smallest piece is held, then the largest is struck
                x, y = g.evaluate(PICK, False)
                moves += [[(14.0, x, y), (16.6, x, y)]]
            if i == round(17.4 * FPS):
                x, y = g.evaluate(PICK, True)
                moves += [[(17.9, x, y), (18.06, x, y)]]
            if i == round(20.5 * FPS):
                g.evaluate("mend()")
            on, at = -1, (0, 0)
            for m in moves:
                if where(m, t):
                    on, at = 1, where(m, t)
                elif m[0][0] - 0.4 < t < m[0][0]:
                    on, at = 0, m[0][1:]  # the finger hovers before it comes down
            g.evaluate("([x,y,on,dt])=>{put(x,y,on);film(dt)}", [*at, on, 1 / FPS])
            if i % o.every == 0:
                ff.stdin.write(g.screenshot(type="jpeg", quality=97))
        b.close()
    ff.stdin.close()
    assert ff.wait() == 0
    rate = int(5.6e6 * 8 / END)  # two passes, so that it lands under 6 MB
    for n in (1, 2):
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-loglevel",
                "error",
                "-i",
                str(big),
                *code,
                "-b:v",
                str(rate),
                "-pass",
                str(n),
                "-passlogfile",
                str(out / "pass"),
                *(["-f", "null", "-"] if n == 1 else [str(small)]),
            ],
            check=True,
        )
    for f in out.glob("pass*"):
        f.unlink()
    print(small.name, round(small.stat().st_size / 1e6, 2), "MB")
