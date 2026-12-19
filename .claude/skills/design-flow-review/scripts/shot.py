"""Screenshot an HTML file (or a viewer deep link) with headless Edge/Chrome, so you can look at what you built.

  python shot.py file.html out.png [--hash "flow=f3&sel=scr-1"] [--size 1700x1100] [--wait 9000]

Full-page screenshots of long docs often come out blank; screenshot the viewer (or a small excerpt file) instead.
"""
import os
import pathlib
import shutil
import subprocess
import sys

CANDIDATES = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
]


def browser():
    for c in [os.environ.get("BROWSER_BIN")] + CANDIDATES:
        if c and pathlib.Path(c).exists():
            return c
    for n in ("google-chrome", "chromium", "chromium-browser", "microsoft-edge", "msedge", "chrome"):
        if shutil.which(n):
            return shutil.which(n)
    raise SystemExit("No Chrome/Edge found; set BROWSER_BIN")


def arg(name, default):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    src, out = pathlib.Path(sys.argv[1]).resolve(), pathlib.Path(sys.argv[2]).resolve()
    url = src.as_uri() + ("#" + arg("--hash", "") if arg("--hash", "") else "")
    w, h = arg("--size", "1700x1100").split("x")
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([browser(), "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--window-size={w},{h}",
                    f"--virtual-time-budget={arg('--wait', '9000')}", f"--screenshot={out}", url], capture_output=True, timeout=180)
    print(out if out.exists() else "screenshot failed")
