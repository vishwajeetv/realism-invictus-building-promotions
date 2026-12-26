"""Extract land edits from a WorldBuilder export into a map patch (src/maps/<name>.json) the build applies.

    python tools\\map_patch.py <your export .CivBeyondSwordWBSave> <patch name> [--base "<RI scenario file name>"]

Only the land is taken: plot type (flat/hills/peak/water), terrain, feature, resource and rivers. Everything else in an
export of a running game (turn, leaders, culture, revealed map, units, roads) is left behind, so the new scenario starts
clean. Tiles changed by the game itself are skipped: a city founded on a tile clears its forest/flood plain, and
an isolated feature-only change far from the other edits (forest growth) isn't an edit either.
"""
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RI = REPO.parent / "Realism"
LAND = ("isNOfRiver", "isWOfRiver", "RiverNSDirection", "RiverWEDirection", "BonusType", "FeatureType", "TerrainType", "PlotType")
NEAR = 3  # an edit with no other edit within this many tiles is treated as the game's doing, not yours


def plots(text):
    """{(x, y): (land lines in file order, has a city)} for every plot block."""
    out = {}
    for m in re.finditer(r"BeginPlot\r?\n(.*?)EndPlot", text, re.S):
        body = m.group(1)
        xy = re.search(r"x=(\d+),y=(\d+)", body)
        top = re.split(r"\r?\n\t(?:BeginUnit|BeginCity)", body)[0]  # plot lines come before units/cities
        lines = [ln.strip() for ln in top.splitlines()]
        land = [ln for ln in lines if ln.split("=")[0].split(",")[0] in LAND]
        out[(int(xy.group(1)), int(xy.group(2)))] = (land, "BeginCity" in body)
    return out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 2:
        raise SystemExit(__doc__)
    export, name = Path(args[0]), args[1]
    base_name = sys.argv[sys.argv.index("--base") + 1] if "--base" in sys.argv else "RI Huge World Map Scenario.CivBeyondSwordWBSave"
    base_rel = next(p.relative_to(RI).as_posix() for d in ("PrivateMaps", "PublicMaps") for p in (RI / d).glob(base_name))
    base = plots((RI / base_rel).read_bytes().decode("latin-1"))
    mine = plots(export.read_bytes().decode("latin-1"))
    if base.keys() != mine.keys():
        raise SystemExit("the export isn't the same map as the base scenario (different size)")
    norm = lambda ls: sorted(ls)
    changed = {k for k in base if norm(base[k][0]) != norm(mine[k][0])}
    city = {k for k in changed if mine[k][1] and not base[k][1]}
    rest = changed - city
    width = max(x for x, _ in base) + 1
    near = lambda a, b: min(abs(a[0] - b[0]), width - abs(a[0] - b[0])) <= NEAR and abs(a[1] - b[1]) <= NEAR
    feature_only = lambda k: ({ln for ln in base[k][0] if not ln.startswith("FeatureType")}
                              == {ln for ln in mine[k][0] if not ln.startswith("FeatureType")})
    # forest growth / a jungle dying: a lone feature-only change. A lone resource or terrain change is still an edit.
    lone = {k for k in rest if feature_only(k) and not any(o != k and near(k, o) for o in rest)}
    keep = sorted(rest - lone)
    out = REPO / "src" / "maps" / f"{name}.json"
    old = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {}
    patch = {"title": old.get("title", name.replace("_", " ")), "base": base_rel, "source": export.name,
             "tiles": {f"{x},{y}": mine[(x, y)][0] for x, y in keep}}
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(patch, indent=1) + "\n", encoding="utf-8")
    print(f"{len(keep)} edited tiles -> {out.relative_to(REPO)}")
    print(f"skipped: {len(city)} tiles changed by a city being founded, {len(lone)} isolated: {sorted(lone)}")


if __name__ == "__main__":
    main()
