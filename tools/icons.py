"""Generate RI-mod's promotion buttons in Realism Invictus's style.

RI's tradition/doctrine buttons are a gold embossed emblem on a textured coloured tile in a silver bevelled frame,
with tiers shown as gold stars (a gateway shows a gold ribbon). Only the emblems are painted by Google's
Nano Banana Pro (Gemini 3 Pro Image), nine per image on a flat magenta background; this script draws the tile,
frame, stars and ribbon itself, so every button matches. Tiers of one stage share one emblem.

    set GEMINI_API_KEY=...            # never stored in the repo
    python tools/icons.py --plan      # list motifs and sheets, no API calls
    python tools/icons.py --sheets 1  # generate only the first sheet (style check)
    python tools/icons.py             # generate everything still missing, then compose all buttons

Paid images are cached in .icon_cache/ (git-ignored), so re-runs never pay twice. Output: src/icons/<button>.dds
(64Ã—64, 32-bit) plus docs/icons-preview.png.
"""
import base64
import hashlib
import json
import os
import random
import re
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).parent))
import build  # noqa: E402  (design, slug)
import dds  # noqa: E402

REPO = build.REPO
DESIGN = build.DESIGN
CACHE = REPO / ".icon_cache"
OUT = REPO / "src" / "icons"
PNG_OUT = REPO / "docs" / "plan" / "icons-rimod"  # browsers can't show DDS: PNG copies for the plan page
STYLE_REF = CACHE / "style_reference.png"  # a strip of RI's own buttons (RI's art: local only, never committed)
MODEL = "gemini-3-pro-image-preview"
PRICE = 0.134  # USD per 1K image, standard rate (Batch API is half)

TILE = {  # background colour per category (RI's traditions/doctrines are purple)
    "CHAIN": (128, 32, 38), "SINGLE": (22, 96, 92), "COMBO": (150, 78, 20), "WONDER": (24, 104, 58),
    "TRADITION": (104, 34, 128), "DOCTRINE": (104, 34, 128), "RELIGION": (30, 46, 120), "TEMP": (60, 18, 18),
    "CIVILIAN": (58, 72, 88), "RESOURCE": (96, 84, 26),
}


# ------------------------------------------------------------------------------------------------ motifs
def motifs():
    """One emblem per motif; each user is (promotion name, stars, ribbon)."""
    out = []
    H = DESIGN["history"]

    def hist(k):
        return H.get(k) or H.get(re.sub(r"\s+[IVX]+$", "", k)) or ""

    for fam in DESIGN["families"]:
        for st in fam["stages"]:
            users = [(p["n"], j + 1, False) for j, p in enumerate(st["promos"])]
            out.append(dict(key=f"{fam['id']}_{build.slug(st['name'])}", cat="CHAIN", title=st["name"],
                            context=f"{fam['name']}: {hist(st['name']) or fam['idea']}", users=users))
    for s in DESIGN["singles"]:
        base = re.sub(r"\s+[IVX]+$", "", s["promos"][0]["n"])
        users = [(p["n"], j + 1, False) for j, p in enumerate(s["promos"])] if len(s["promos"]) > 1 else [(s["promos"][0]["n"], 0, False)]
        out.append(dict(key=f"SINGLE_{build.slug(base)}", cat="SINGLE", title=base, context=hist(s["promos"][0]["n"]) or ", ".join(s["promos"][0]["fx"]), users=users))
    for c in DESIGN["combos"]:
        out.append(dict(key=f"COMBO_{build.slug(c['n'])}", cat="COMBO", title=c["n"], context=f"combines {c['needs'][0]} and {c['needs'][1]}; {', '.join(c['fx'])}", users=[(c["n"], 0, False)]))
    for w in DESIGN["wonders"]:
        out.append(dict(key=f"WONDER_{build.slug(w['name'])}", cat="WONDER", title=w["name"], context=f"granted by a great wonder; {', '.join(w['fx'])}", users=[(w["name"], 0, False)]))
    for t in DESIGN["traditions"]:
        out.append(dict(key=f"TRADITION_{build.slug(t['name'])}", cat="TRADITION", title=t["promo"]["name"], context=f"{t['name']}: {hist(t['name'])}", users=[(t["promo"]["name"], 0, False)]))
    for d in DESIGN["doctrines"]:
        users = [(d["gateway"], 0, True)] + [(p["n"], j + 1, False) for j, p in enumerate(d["line"])]
        out.append(dict(key=f"DOCTRINE_{build.slug(d['name'])}", cat="DOCTRINE", title=d["name"], context=hist(d["name"]) or d["why"], users=users))
    for r in DESIGN["religion_lines"]:
        out.append(dict(key=f"RELIGION_{build.slug(r['rel'])}", cat="RELIGION", title=f"{r['rel']} warriors", context=r["h"],
                        users=[(r["a"]["n"], 1, False), (r["b"]["n"], 2, False)]))
    out.append(dict(key="TEMP_TERRIFIED", cat="TEMP", title="Terrified", context="a shaken soldier, fear", users=[("Terrified", 0, False)]))
    # later additions start their own sheets (batch), so the sheets above keep their cache keys
    for c in DESIGN.get("civilians", []):
        out.append(dict(key=f"CIVILIAN_{build.slug(c['n'])}", cat="CIVILIAN", batch=1, title=c["n"],
                        context=f"civilian {c['units'].lower()}: {c['h']}", users=[(c["n"], 0, False)]))
    for r in DESIGN.get("resources", []):
        out.append(dict(key=f"RESOURCE_{build.slug(r['n'])}", cat="RESOURCE", batch=2, title=r["n"],
                        context=f"{r['h']} (resource: {', '.join(x.lower() for x in r['r'])})", users=[(r["n"], 0, False)]))
    return out


def sheets(ms):
    out = []
    for batch in sorted({m.get("batch", 0) for m in ms}):
        part = [m for m in ms if m.get("batch", 0) == batch]
        out += [part[i:i + 9] for i in range(0, len(part), 9)]
    return out


# Fixes after reviewing the generated sheets: a better subject for an emblem the model got wrong. Any sheet holding
# one of these titles also gets NO_CAPTIONS (that sheet came back with tiny captions), so only it is regenerated.
HINTS = {
    "War Bonds": "a First World War era war bond certificate with an eagle seal and a stack of coins (no modern symbols)",
    # missionaries of every faith: no symbol of one religion
    "Zealous Preachers": "a travelling preacher with a staff, arm raised, speaking (no religious symbols of any one faith)",
    "Hospitaller Monks": "a hooded monk tending a wounded man with a bowl and bandage (no crosses or symbols of any one faith)",
}
NO_CAPTIONS = ("IMPORTANT: draw no captions, labels, titles, words or letters anywhere in the image, not even tiny ones "
               "under or above the emblems.")


# ------------------------------------------------------------------------------------------------ API
def prompt(sheet):
    lines = "\n".join(f"{i + 1}. {m['title']} - {HINTS.get(m['title'], m['context'][:220])}" for i, m in enumerate(sheet))
    extra = "\n\n" + NO_CAPTIONS if any(m["title"] in HINTS for m in sheet) else ""
    grid, between = "exactly nine separate emblems arranged in a 3 by 3 grid", "all nine emblems"
    if len(sheet) < 9 and sheet[0].get("batch"):  # (older sheets keep their wording, so their cache keys hold)
        grid = (f"exactly {len(sheet)} separate emblems placed in the first {len(sheet)} cells of a 3 by 3 grid (reading "
                f"order; leave the remaining cells empty magenta)")
        between = "all the emblems"
    return f"""Create one square image containing {grid}, evenly spaced,
for the promotion buttons of a Civilization IV strategy-game mod.

Every emblem must look like the attached reference: a single gold embossed metal relief emblem (polished gold with
darker gold engraving and shading, like a heraldic badge), one bold readable silhouette that still reads at 64x64
pixels. Do NOT draw any tile, frame, border, ribbon, stars, background texture, text, letters or numbers - only the
gold emblem itself. The whole background of the image must be one perfectly flat solid magenta colour (#FF00FF),
with clear magenta space around and between {between} so they do not touch.

Subjects, in reading order (left to right, top to bottom):
{lines}{extra}"""


def api_call(text, refs):
    key = os.environ.get("GEMINI_API_KEY")
    if not key:
        raise SystemExit("set GEMINI_API_KEY first")
    parts = [{"text": text}] + [{"inline_data": {"mime_type": "image/png", "data": base64.b64encode(r.read_bytes()).decode()}} for r in refs]
    body = json.dumps({"contents": [{"role": "user", "parts": parts}],
                       "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": {"aspectRatio": "1:1", "imageSize": "1K"}}}).encode()
    endpoints = [
        (f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent", {"x-goog-api-key": key}),
        (f"https://aiplatform.googleapis.com/v1/publishers/google/models/{MODEL}:generateContent?key={key}", {}),
    ]
    last = None
    for url, headers in endpoints:
        for attempt in range(4):
            req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json", **headers})
            try:
                with urllib.request.urlopen(req, timeout=300) as r:
                    data = json.loads(r.read())
                for cand in data.get("candidates", []):
                    for p in cand.get("content", {}).get("parts", []):
                        blob = p.get("inlineData") or p.get("inline_data")
                        if blob:
                            return base64.b64decode(blob["data"])
                raise RuntimeError(f"no image in response: {json.dumps(data)[:300]}")
            except urllib.error.HTTPError as e:
                msg = e.read().decode(errors="replace")[:300]
                last = f"{e.code} {msg}"
                if e.code in (429, 500, 503):
                    time.sleep(10 * (attempt + 1))
                    continue
                break  # auth/format error: try the next endpoint
    raise RuntimeError(f"image API failed: {last}")


def sheet_path(sheet):
    h = hashlib.sha1(prompt(sheet).encode()).hexdigest()[:10]
    return CACHE / f"sheet_{sheet[0]['key'][:24]}_{h}.png"


# ------------------------------------------------------------------------------------------------ slicing
def emblem_alpha(img):
    """Alpha from distance to the (magenta) background sampled at the corners."""
    rgb = img.convert("RGB")
    w, h = rgb.size
    corners = [rgb.getpixel(p) for p in ((2, 2), (w - 3, 2), (2, h - 3), (w - 3, h - 3))]
    bg = tuple(sorted(c[i] for c in corners)[1] for i in range(3))
    r, g, b = rgb.split()
    diff = ImageChops.add(ImageChops.add(ImageChops.difference(r, Image.new("L", r.size, bg[0])),
                                         ImageChops.difference(g, Image.new("L", r.size, bg[1]))),
                          ImageChops.difference(b, Image.new("L", r.size, bg[2])))
    return diff.point(lambda v: 0 if v < 70 else 255 if v > 150 else int((v - 70) * 255 / 80))


def cut_cells(img):
    """Split the sheet into 3Ã—3 cells at the emptiest columns/rows near the thirds."""
    a = emblem_alpha(img)
    w, h = a.size
    colsum = [sum(a.crop((x, 0, x + 1, h)).get_flattened_data()) for x in range(w)]
    rowsum = [sum(a.crop((0, y, w, y + 1)).get_flattened_data()) for y in range(h)]

    def cuts(sums, n):
        out = []
        for k in (1, 2):
            c = n * k // 3
            lo, hi = c - n // 9, c + n // 9
            out.append(min(range(lo, hi), key=lambda i: sums[i]))
        return [0] + out + [n]

    xs, ys = cuts(colsum, w), cuts(rowsum, h)
    # the model sometimes draws thin grid lines between cells: erase anything thinner than ~6px, and cut inside the lines
    hard = a.point(lambda v: 255 if v > 128 else 0).filter(ImageFilter.MinFilter(9)).filter(ImageFilter.MaxFilter(9))
    a = ImageChops.multiply(a, hard.filter(ImageFilter.MaxFilter(5)))
    inset = w // 90
    cells = []
    for j in range(3):
        for i in range(3):
            box = (xs[i] + inset, ys[j] + inset, xs[i + 1] - inset, ys[j + 1] - inset)
            cell, al = img.crop(box).convert("RGBA"), a.crop(box)
            bb = al.point(lambda v: 255 if v > 128 else 0).getbbox()
            if not bb:
                cells.append(None)
                continue
            cell.putalpha(al)
            cells.append(cell.crop(bb))
    return cells


# ------------------------------------------------------------------------------------------------ composing
S = 256  # draw at 4Ã— then downscale to 64


def star(draw, cx, cy, r, fill, outline):
    import math
    pts = []
    for k in range(10):
        ang = -math.pi / 2 + k * math.pi / 5
        rr = r if k % 2 == 0 else r * 0.45
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    draw.polygon(pts, fill=fill, outline=outline)


def tile(cat, seed):
    base = TILE[cat]
    rnd = random.Random(seed)
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    bg = Image.new("RGBA", (S, S), (*base, 255))
    px = bg.load()
    for y in range(S):  # RI's tiles have a fine vertical woven texture
        for x in range(S):
            n = rnd.randint(-14, 14) + (8 if (x // 3) % 2 else -8)
            r, g, b, _ = px[x, y]
            px[x, y] = (max(0, min(255, r + n)), max(0, min(255, g + n)), max(0, min(255, b + n)), 255)
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).rounded_rectangle((6, 6, S - 7, S - 7), radius=34, fill=255)
    img.paste(bg, (0, 0), mask)
    d = ImageDraw.Draw(img)
    for i, col in enumerate([(70, 72, 78), (205, 208, 214), (150, 154, 162), (95, 98, 106)]):  # silver bevel
        d.rounded_rectangle((6 + i * 3, 6 + i * 3, S - 7 - i * 3, S - 7 - i * 3), radius=34 - i * 3, outline=col + (255,), width=3)
    if cat == "WONDER":  # wonders get an inner gold frame
        d.rounded_rectangle((20, 20, S - 21, S - 21), radius=24, outline=(212, 170, 60, 255), width=4)
    return img


def compose(emblem, cat, stars, ribbon, seed):
    img = tile(cat, seed)
    if emblem is not None:
        e = emblem.copy()
        room = (S * 0.64) if (stars or ribbon) else (S * 0.72)
        scale = room / max(e.size)
        e = e.resize((max(1, int(e.width * scale)), max(1, int(e.height * scale))), Image.LANCZOS)
        cy = S // 2 - (20 if (stars or ribbon) else 0)
        shadow = Image.new("RGBA", e.size, (0, 0, 0, 0))
        shadow.putalpha(e.getchannel("A").point(lambda v: v * 0.55))
        img.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(4)), (S // 2 - e.width // 2 + 4, cy - e.height // 2 + 5))
        img.alpha_composite(e, (S // 2 - e.width // 2, cy - e.height // 2))
    d = ImageDraw.Draw(img)
    gold, dark = (236, 196, 72, 255), (120, 84, 18, 255)
    if ribbon:  # gateway: a gold scroll banner like RI's
        d.rounded_rectangle((58, 186, S - 58, 214), radius=6, fill=gold, outline=dark, width=3)
        d.polygon([(58, 190), (40, 200), (58, 210)], fill=gold, outline=dark)
        d.polygon([(S - 58, 190), (S - 40, 200), (S - 58, 210)], fill=gold, outline=dark)
    for k in range(stars):
        cx = S // 2 + (k - (stars - 1) / 2) * 52
        star(d, cx, 204, 21, gold, dark)
    out = img.resize((64, 64), Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=1, percent=60, threshold=2))
    return out


def save_dds(img, path):
    dds.write_bgra(path, 64, 64, list(img.convert("RGBA").get_flattened_data()))


# ------------------------------------------------------------------------------------------------ main
def main():
    ms = motifs()
    shs = sheets(ms)
    n_users = sum(len(m["users"]) for m in ms)
    print(f"{len(ms)} emblems for {n_users} buttons, on {len(shs)} sheets of 9")
    if "--plan" in sys.argv:
        for i, sh in enumerate(shs):
            print(f"sheet {i + 1}: " + "; ".join(m["title"] for m in sh))
        return
    limit = int(sys.argv[sys.argv.index("--sheets") + 1]) if "--sheets" in sys.argv else len(shs)
    CACHE.mkdir(exist_ok=True)
    todo = [sh for sh in shs[:limit] if not sheet_path(sh).exists()]
    print(f"to generate: {len(todo)} sheets (~${len(todo) * PRICE:.2f} at standard rates)")

    def gen(sh):
        png = api_call(prompt(sh), [STYLE_REF])
        sheet_path(sh).write_bytes(png)
        return sh[0]["title"]

    with ThreadPoolExecutor(max_workers=3) as ex:
        for done in ex.map(gen, todo):
            print("  generated sheet starting with", done)

    OUT.mkdir(parents=True, exist_ok=True)
    PNG_OUT.mkdir(parents=True, exist_ok=True)
    made, missing, previews = 0, [], []
    for sh in shs[:limit]:
        p = sheet_path(sh)
        if not p.exists():
            missing += [m["title"] for m in sh]
            continue
        cells = cut_cells(Image.open(p))
        for m, cell in zip(sh, cells):
            if cell is None:
                missing.append(m["title"])
            for name, stars, ribbon in m["users"]:
                img = compose(cell, m["cat"], stars, ribbon, m["key"])
                save_dds(img, OUT / f"{build.slug(name).lower()}.dds")
                img.save(PNG_OUT / f"{build.slug(name).lower()}.png", optimize=True)  # for the plan page
                previews.append(img)
                made += 1
    if previews:
        cols = 24
        rows = (len(previews) + cols - 1) // cols
        sheet = Image.new("RGBA", (cols * 68, rows * 68), (32, 30, 26, 255))
        for i, im in enumerate(previews):
            sheet.alpha_composite(im, ((i % cols) * 68 + 2, (i // cols) * 68 + 2))
        sheet.save(REPO / "docs" / "icons-preview.png")
    print(f"buttons written: {made}; emblems missing: {len(missing)} {missing[:10]}")


if __name__ == "__main__":
    main()
