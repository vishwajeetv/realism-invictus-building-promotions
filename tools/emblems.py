"""Cut the gold emblems out of the cached paintings (.icon_cache) for the web page: transparent WebP, no API calls.

    python tools/emblems.py [path to .icon_cache]
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image, ImageChops

sys.path.insert(0, str(Path(__file__).parent))
import build  # noqa: E402
import icons  # noqa: E402

OUT = build.REPO / "docs" / "chronicle" / "emblems"
SIZE = 320


def wanted():
    """Chain stages, single-building chains, combinations, and the wonders that cap a chain."""
    caps = {f"WONDER_{build.slug(w['name'])}" for w in build.DESIGN["wonders"] if w.get("cap")}
    return lambda m: m["cat"] in ("CHAIN", "SINGLE", "COMBO") or m["key"] in caps


def one(job):
    path, sheet, keys = job
    done = []
    for m, cell in zip(sheet, icons.cut_cells(Image.open(path))):
        if m["key"] in keys and cell is not None:
            r, g, b, a = cell.split()  # gold never has more blue than green: removes the magenta fringe
            cell = Image.merge("RGBA", (r, g, ImageChops.darker(b, g), a))
            cell.thumbnail((SIZE, SIZE), Image.LANCZOS)
            cell.save(OUT / f"{build.slug(m['title']).lower()}.webp", quality=86, method=6)
            done.append(m["key"])
    return done


def main():
    if len(sys.argv) > 1:
        icons.CACHE = Path(sys.argv[1])
    OUT.mkdir(parents=True, exist_ok=True)
    want, jobs, need = wanted(), [], set()
    for sh in icons.sheets(icons.motifs()):
        keys = {m["key"] for m in sh if want(m)}
        need |= keys
        if keys:
            jobs.append((icons.sheet_path(sh), sh, keys))
    with ProcessPoolExecutor(max_workers=6) as ex:
        done = {k for r in ex.map(one, jobs) for k in r}
    print(f"{len(done)}/{len(need)} emblems; missing {sorted(need - done)}")


if __name__ == "__main__":
    main()
