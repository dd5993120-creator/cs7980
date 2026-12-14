"""Build the poster: the charts, then Edge prints docs/poster/poster.html to docs/poster/poster.pdf (48 x 36 in).

    python tools/poster/build_poster.py [--preview DIR]

--preview DIR also renders the PDF to PNG files in DIR for checking: the whole page and each column.
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HTML = ROOT / "docs" / "poster" / "poster.html"
PDF = ROOT / "docs" / "poster" / "poster.pdf"
EDGE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")


def main() -> None:
    subprocess.run([sys.executable, str(Path(__file__).with_name("poster_figures.py"))], check=True)
    # Its own profile, so it never attaches to a running Edge. msedge.exe can return before its child process has
    # written the PDF, so wait for the file to appear and stop growing.
    profile = Path(tempfile.gettempdir()) / "edge-poster-profile"
    PDF.unlink(missing_ok=True)
    subprocess.run([str(EDGE), "--headless=new", "--disable-gpu", "--no-first-run", "--no-pdf-header-footer",
                    f"--user-data-dir={profile}", f"--print-to-pdf={PDF}", HTML.as_uri()], check=True, timeout=300)
    size, deadline = -1, time.time() + 180
    while time.time() < deadline:
        if PDF.exists() and PDF.stat().st_size == size > 0:
            break
        size = PDF.stat().st_size if PDF.exists() else -1
        time.sleep(2)
    else:
        raise SystemExit(f"Edge wrote no PDF at {PDF}")
    import pymupdf

    doc = pymupdf.open(PDF)
    page = doc[0]
    print(f"{PDF.name}: {doc.page_count} page(s), {page.rect.width / 72:.2f} x {page.rect.height / 72:.2f} in, "
          f"fonts: {sorted({f[3] for f in page.get_fonts()})}")
    if "--preview" in sys.argv:
        out = Path(sys.argv[sys.argv.index("--preview") + 1])
        out.mkdir(parents=True, exist_ok=True)
        page.get_pixmap(dpi=24).save(out / "poster_full.png")
        # header, then the four columns (x ranges in inches, from poster.html's grid)
        cols = [(0.75, 11.35), (11.85, 23.75), (24.25, 35.9), (36.4, 47.25)]
        page.get_pixmap(dpi=40, clip=pymupdf.Rect(0, 0, 48 * 72, 5.4 * 72)).save(out / "poster_header.png")
        for i, (x0, x1) in enumerate(cols, 1):
            for j, (y0, y1) in enumerate([(4.8, 20.6), (20.0, 36.0)], 1):
                clip = pymupdf.Rect(x0 * 72, y0 * 72, x1 * 72, y1 * 72)
                page.get_pixmap(dpi=40, clip=clip).save(out / f"poster_col{i}_{j}.png")
        print("previews in", out)


if __name__ == "__main__":
    main()
