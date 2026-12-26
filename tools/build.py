"""Build RI-mod: copy Realism Invictus into this folder, then patch our design (src/design.json) in.

Data files only. Every XML change is made as text on top of RI's own files, so RI's formatting and comments survive,
and every new entry is cloned from a real RI entry so element order always matches RI's schemas.

    python tools/build.py              # full build
    python tools/build.py --skip-copy  # re-patch only (the files we patch are always restored from RI first)
    python tools/build.py --package    # also make dist/RI-Building-Promotions-RI-<version>.zip for players
"""
import functools
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import dds  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
RI = REPO.parent / "Realism"
XML = REPO / "Assets" / "XML"
MOD_NAME = "RI-mod"
RI_VERSION = "4.0"  # the RI release this branch targets; names the player package
BUTTON_DIR = "Art/Interface/Buttons/Promotions/RIMod"
DESIGN = json.loads((REPO / "src" / "design.json").read_text(encoding="utf-8"))

LAND = ["MELEE", "RECON", "ARCHER", "MOUNTED", "MOUNTED_LIGHT", "SIEGE", "GUN", "ARMOR"]
NAVAL = ["NAVAL", "NAVAL_SAILING_SHIP", "NAVAL_TORPEDO_BOAT", "NAVAL_DESTROYER", "NAVAL_CRUISER", "NAVAL_CAPITAL_SHIP",
         "NAVAL_SUBMARINE", "NAVAL_CARRIER"]
ALL_COMBAT = LAND + ["HELICOPTER"] + NAVAL

PATCHED = [  # every RI file we modify; restored from RI before patching so builds are repeatable
    "Assets/XML/Units/CIV4PromotionInfos.xml", "Assets/XML/Units/CIV4DetrimentInfos.xml",
    "Assets/XML/Units/TR_GreatPerson_CIV4UnitInfos.xml", "Assets/XML/Buildings/CIV4BuildingClassInfos.xml",
    "Assets/XML/Art/CIV4ArtDefines_Misc.xml", "Assets/Python/Components/CvModName.py", "Assets/Python/CvEventManager.py",
    "Assets/XML/Civilizations/CIV4LeaderHeadInfos.xml",
] + [f"Assets/XML/Buildings/{p.name}" for p in (RI / "Assets" / "XML" / "Buildings").glob("*BuildingInfos.xml")] \
  + [p.relative_to(RI).as_posix() for d in ("PrivateMaps", "PublicMaps") for p in (RI / d).glob("*.CivBeyondSwordWBSave")]

warnings = []


# ------------------------------------------------------------------------------------------------ text helpers
def read(rel):
    return (REPO / rel).read_bytes().decode("latin-1")  # lossless round trip for RI's files


def write(rel, text):
    (REPO / rel).write_bytes(text.encode("latin-1"))


LATIN1_MAP = {"—": "-", "–": "-", "−": "-", "→": "->", "’": "'", "‘": "'", "“": '"', "”": '"', "…": "...", "·": "-"}


def latin1(s):
    """Civ IV text is ISO-8859-1: keep what fits, transliterate the rest (sōhei -> sohei, em dash -> hyphen)."""
    out = []
    for ch in s:
        if ord(ch) < 256:
            out.append(ch)
        elif ch in LATIN1_MAP:
            out.append(LATIN1_MAP[ch])
        else:
            base = "".join(c for c in unicodedata.normalize("NFKD", ch) if ord(c) < 256 and not unicodedata.combining(c))
            out.append(base or "?")
    return "".join(out)


def xml_escape(s):
    return latin1(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def slug(name):
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Z0-9]+", "_", s.upper()).strip("_")


def block(text, tag, type_value):
    """Return (start, end) of the <tag>…</tag> block whose <Type> is type_value."""
    m = re.search(rf"<Type>{re.escape(type_value)}</Type>", text)
    if not m:
        raise SystemExit(f"template {type_value} not found")
    start = text.rfind(f"<{tag}>", 0, m.start())
    end = text.index(f"</{tag}>", m.start()) + len(f"</{tag}>")
    return start, end


def set_tag(blk, tag, value):
    new, n = re.subn(rf"<{tag}>[^<]*</{tag}>|<{tag}/>", f"<{tag}>{value}</{tag}>", blk, count=1)
    if not n:
        raise SystemExit(f"tag {tag} missing in template")
    return new


def set_list(blk, tag, inner_xml):
    """Replace <tag/> or <tag>…</tag> with a list; inner_xml empty → <tag/>."""
    pat = rf"<{tag}/>|<{tag}>.*?</{tag}>"
    repl = f"<{tag}/>" if not inner_xml else f"<{tag}>{inner_xml}\n\t\t\t</{tag}>"
    new, n = re.subn(pat, lambda _: repl, blk, count=1, flags=re.S)
    if not n:
        raise SystemExit(f"list {tag} missing in template")
    return new


def items(item_tag, pairs, key_tag, val_tag):
    return "".join(f"\n\t\t\t\t<{item_tag}>\n\t\t\t\t\t<{key_tag}>{k}</{key_tag}>\n\t\t\t\t\t<{val_tag}>{v}</{val_tag}>\n\t\t\t\t</{item_tag}>"
                   for k, v in pairs)


# ------------------------------------------------------------------------------------------------ effects
SCALARS = ["bBlitz", "bAmphib", "bRiver", "bEnemyRoute", "bAlwaysHeal", "bHillsDoubleMove", "bImmuneToFirstStrikes",
           "iVisibilityChange", "iMovesChange", "iAirRangeChange", "iInterceptChange", "iEvasionChange", "iWithdrawalChange",
           "iCargoChange", "iCollateralDamageChange", "iCollateralTargetsChange", "iBombardRateChange", "iFirstStrikesChange",
           "iChanceFirstStrikesChange", "iEnemyHealChange", "iNeutralHealChange", "iFriendlyHealChange", "iSameTileHealChange",
           "iAdjacentTileHealChange", "iCombatPercent", "iCityAttack", "iCityDefense", "iHillsAttack", "iHillsDefense",
           "iRevoltProtection", "iCollateralDamageProtection", "iPillageChange", "iUpgradeDiscount", "iExperiencePercent",
           "iExtraBarbarianMaxXPValue", "iExtraBarbarianCombatModifier"]
LISTS = {  # list tag → (item tag, key tag, value tag)
    "TerrainAttacks": ("TerrainAttack", "TerrainType", "iTerrainAttack"), "TerrainDefenses": ("TerrainDefense", "TerrainType", "iTerrainDefense"),
    "FeatureAttacks": ("FeatureAttack", "FeatureType", "iFeatureAttack"), "FeatureDefenses": ("FeatureDefense", "FeatureType", "iFeatureDefense"),
    "UnitCombatMods": ("UnitCombatMod", "UnitCombatType", "iUnitCombatMod"), "DomainMods": ("DomainMod", "DomainType", "iDomainMod"),
    "TerrainDoubleMoves": ("TerrainDoubleMove", "TerrainType", "bTerrainDoubleMove"),
    "FeatureDoubleMoves": ("FeatureDoubleMove", "FeatureType", "bFeatureDoubleMove"),
    "FeatureDamageImmunities": ("FeatureDamageImmunity", "FeatureType", "bFeatureDamageImmunity"),
}
ABILITIES = {
    "aura: inspires adjacent units (+5% morale)": ("AidType", "AID_INSPIRATION"),
    "aura: helps adjacent units dig in (RI Fort aid)": ("AidType", "AID_FORT"),
    "aura: spots for adjacent units (RI Recon aid)": ("AidType", "AID_RECON"),
    "aura: combined-arms support to adjacent units (RI aid)": ("AidType", "AID_COMBINED_ARMS"),
    "terrifies enemies within 2 tiles (fear)": ("DetrimentType", "DETRIMENT_RIMOD_TERROR"),
    "terrifies enemy horses within 2 tiles (RI elephant fear)": ("DetrimentType", "DETRIMENT_ELEPHANT"),
    "suppresses enemy units on the shore (RI shore bombardment)": ("DetrimentType", "DETRIMENT_SHORE1"),
    "immune to reef damage": ("FeatureDamageImmunities", "FEATURE_REEF"),
    "immune to fallout damage": ("FeatureDamageImmunities", "FEATURE_FALLOUT"),
    "can attack more than once per turn (blitz)": ("bBlitz", 1),
    "immune to first strikes": ("bImmuneToFirstStrikes", 1),
    "always heals, even after moving": ("bAlwaysHeal", 1),
    "uses enemy roads": ("bEnemyRoute", 1),
    "ignores river penalty": ("bRiver", 1),
    "amphibious (no penalty attacking from ships)": ("bAmphib", 1),
    "double move on hills": ("bHillsDoubleMove", 1),
}
SIMPLE = {"strength": "iCombatPercent", "city defense": "iCityDefense", "city attack": "iCityAttack", "hills defense": "iHillsDefense",
          "hills attack": "iHillsAttack", "withdrawal": "iWithdrawalChange", "first strike": "iFirstStrikesChange",
          "first-strike chance": "iChanceFirstStrikesChange", "first-strike chances": "iChanceFirstStrikesChange",
          "collateral protection": "iCollateralDamageProtection", "collateral damage": "iCollateralDamageChange",
          "collateral target": "iCollateralTargetsChange", "bombard": "iBombardRateChange", "sight": "iVisibilityChange",
          "move": "iMovesChange", "air range": "iAirRangeChange", "intercept": "iInterceptChange", "evasion": "iEvasionChange",
          "XP gain": "iExperiencePercent", "revolt protection": "iRevoltProtection", "pillage gold": "iPillageChange",
          "cargo": "iCargoChange", "max XP from barbarians": "iExtraBarbarianMaxXPValue", "vs. barbarians": "iExtraBarbarianCombatModifier"}
HEAL = {"in friendly territory": ["iFriendlyHealChange"], "in neutral territory": ["iNeutralHealChange"],
        "in enemy territory": ["iEnemyHealChange"], "to adjacent units": ["iAdjacentTileHealChange"],
        "on same tile": ["iSameTileHealChange"], "everywhere": ["iFriendlyHealChange", "iNeutralHealChange", "iEnemyHealChange"]}
VS = {"melee": ["MELEE"], "mounted": ["MOUNTED", "MOUNTED_LIGHT"], "archer": ["ARCHER"], "gun": ["GUN"], "siege": ["SIEGE"],
      "recon": ["RECON"], "armor": ["ARMOR"]}
PLACE = {"forest": ("Feature", "FEATURE_FOREST"), "jungle": ("Feature", "FEATURE_JUNGLE"), "desert": ("Terrain", "TERRAIN_DESERT"),
         "grassland": ("Terrain", "TERRAIN_GRASS"), "plains": ("Terrain", "TERRAIN_PLAINS"), "tundra": ("Terrain", "TERRAIN_TUNDRA"),
         "snow": ("Terrain", "TERRAIN_SNOW"), "coast": ("Terrain", "TERRAIN_COAST"), "coast tiles": ("Terrain", "TERRAIN_COAST"),
         "coastal waters": ("Terrain", "TERRAIN_COAST"), "hills": ("Hills", None)}


def parse_effects(fx, who):
    e = {"scalars": {}, "lists": {k: [] for k in LISTS}, "AidType": None, "DetrimentType": None}

    def add(tag, n):
        e["scalars"][tag] = e["scalars"].get(tag, 0) + n

    for f in fx:
        if f in ABILITIES:
            tag, v = ABILITIES[f]
            if tag in ("AidType", "DetrimentType"):
                if e[tag]:
                    raise SystemExit(f"{who}: two {tag} values")
                e[tag] = v
            elif tag in LISTS:
                e["lists"][tag].append((v, 1))
            else:
                e["scalars"][tag] = v
            continue
        if f.startswith("double move "):
            for word in re.split(r" & ", re.sub(r"^double move (in|on) ", "", f)):
                kind, key = PLACE[word]
                e["lists"][f"{kind}DoubleMoves"].append((key, 1))
            continue
        m = re.match(r"^([+\-−])(\d+)(%?)\s+(.+)$", f)
        if not m:
            raise SystemExit(f"{who}: can't map effect '{f}'")
        n = int(m.group(2)) * (1 if m.group(1) == "+" else -1)
        rest = m.group(4)
        if rest == "upgrade cost":
            add("iUpgradeDiscount", -n)
        elif rest in SIMPLE:
            add(SIMPLE[rest], n)
        elif rest.startswith("heal "):
            for tag in HEAL[rest[5:]]:
                add(tag, n)
        elif rest.startswith("vs. "):
            what = rest[4:]
            if what == "naval":
                e["lists"]["DomainMods"].append(("DOMAIN_SEA", n))
            else:
                e["lists"]["UnitCombatMods"] += [(f"UNITCOMBAT_{u}", n) for u in VS[what]]
        elif re.search(r"(defense|attack)$", rest) or rest.startswith("defense on "):
            kind = "Defense" if "defense" in rest else "Attack"
            place = re.sub(r"^defense on ", "", re.sub(r" (defense|attack)$", "", rest))
            for word in place.split(" & "):
                cat, key = PLACE[word]
                if cat == "Hills":
                    add(f"iHills{kind}", n)
                else:
                    e["lists"][f"{cat}{kind}s"].append((key, n))
        else:
            raise SystemExit(f"{who}: can't map effect '{f}'")
    return e


# ------------------------------------------------------------------------------------------------ the design → records
promos = []      # dicts: id, name, units, special, temporary, prereq, ors, tech, religion, effects, help, cat
by_name = {}
grants = {}      # building class key → promotion id
new_buildings = []  # traditions/doctrines


def promo(name, units, fx, cat, special=False, prereq=None, ors=(), tech=None, religion=None, help_text=None, temporary=False):
    pid = f"PROMOTION_RIMOD_{slug(name)}"
    if name in by_name:
        raise SystemExit(f"duplicate promotion name {name}")
    rec = dict(id=pid, name=name, units=list(dict.fromkeys(units)), special=special, temporary=temporary, prereq=prereq,
               ors=list(ors), tech=tech, religion=religion, effects=parse_effects(fx, name), fx=fx, help=help_text, cat=cat)
    promos.append(rec)
    by_name[name] = rec
    return rec


def history(key):
    h = DESIGN["history"]
    return h.get(key) or h.get(re.sub(r"\s+[IVX]+$", "", key))


_english = {}


def english(tag):
    """English text of a TXT_KEY: RI's text first, then the base game's (BTS, Warlords, vanilla) like the game does.
    Used for names only, so ASCII is all we rely on."""
    if not _english:
        game = Path(os.environ.get("CIV4_DIR") or REPO.parents[2])  # set CIV4_DIR to build outside the game folder
        dirs = [XML / "Text", game / "Beyond the Sword/Assets/XML/Text", game / "Warlords/Assets/XML/Text", game / "Assets/XML/Text"]
        for f in [f for d in dirs for f in sorted(d.glob("*.xml"))]:
            for m in re.finditer(r"<Tag>([^<]+)</Tag>\s*<English>(?:\s*<Text>)?([^<]*)", f.read_bytes().decode("latin-1")):
                _english.setdefault(m.group(1), m.group(2).strip())
    return _english.get(tag) or tag


@functools.lru_cache(maxsize=None)
def descriptions(rel, tag, prefix):
    """{key without prefix: English name} for every <tag> entry of an RI info file."""
    out = {}
    for m in re.finditer(rf"<{tag}>.*?</{tag}>", read(rel), re.S):
        k = re.search(rf"<Type>{prefix}([^<]+)</Type>", m.group(0))
        dm = re.search(r"<Description>([^<]+)</Description>", m.group(0))
        if k and dm:
            out[k.group(1)] = english(dm.group(1))
    return out


def bonus_local(key):
    """Raw resources are placed on the map; processed ones (Bronze, Steel ...) have no tile (iPlacementOrder -1)."""
    m = re.search(rf"<Type>BONUS_{key}</Type>.*?<iPlacementOrder>(-?\d+)", read("Assets/XML/Terrain/CIV4BonusInfos.xml"), re.S)
    if not m:
        raise SystemExit(f"resources: no BONUS_{key}")
    return int(m.group(1)) >= 0


def resource_help(rs):
    bnames = descriptions("Assets/XML/Buildings/CIV4BuildingClassInfos.xml", "BuildingClassInfo", "BUILDINGCLASS_")
    rnames = descriptions("Assets/XML/Terrain/CIV4BonusInfos.xml", "BonusInfo", "BONUS_")
    local = {bonus_local(r) for r in rs["r"]}
    if len(local) != 1:
        raise SystemExit(f"{rs['n']}: mixes raw and processed resources")
    bl = [f"any {b[2:].lower()}" if b.startswith("*_") else bnames[b] for b in rs["b"]]
    rl = [rnames[r] for r in rs["r"]]
    rs["local"] = local.pop()
    rs["names"] = {"b": bl, "r": rl}
    where = " The resource must be on the city's own tiles and connected." if rs["local"] else ""
    return f"{rs['h']} Given to units trained in a city with {' or '.join(bl)} and {' or '.join(rl)}.{where}"


def collect(class_tech, class_kind):
    for fam in DESIGN["families"]:
        prev_top = None
        for st in fam["stages"]:
            gate = st.get("gate") or next((class_tech.get(b) for b in st["b"] if not b.startswith("*_")), None)
            hist = history(st["name"])
            for j, p in enumerate(st["promos"]):
                units = fam["units"]
                head = f"{fam['name']} chain, {st['name']} stage."
                if j == 0:
                    first = prev_top is None
                    rec = promo(p["n"], units, p["fx"], fam["id"], special=first, ors=[] if first else [prev_top["id"]],
                                tech=None if first else gate, help_text=f"{head} {hist or ''}".strip())
                    for b in st["b"]:
                        grants.setdefault(b, rec["id"])
                else:
                    rec = promo(p["n"], units, p["fx"], fam["id"], ors=[last["id"]], help_text=f"{head} {hist or ''}".strip())
                last = rec
            prev_top = last
    for s in DESIGN["singles"]:
        hist = history(s["promos"][0]["n"])
        last = None
        for j, p in enumerate(s["promos"]):
            rec = promo(p["n"], s["units"], p["fx"], "SINGLE", special=j == 0, ors=[last["id"]] if last else [], help_text=hist)
            if j == 0:
                for b in s["b"]:
                    grants.setdefault(b, rec["id"])
            last = rec
    for c in DESIGN["combos"]:
        a, b = (by_name[n]["id"] for n in c["needs"])
        promo(c["n"], c["units"], c["fx"], "COMBO", prereq=a, ors=[b],
              help_text=f"Combination: requires both {c['needs'][0]} and {c['needs'][1]}.")
    for w in DESIGN["wonders"]:
        rec = promo(w["name"], w["units"], w["fx"], "WONDER", special=True,
                    help_text=f"Granted to units trained in the city with this wonder.")
        grants[w["w"]] = rec["id"]
    for t in DESIGN["traditions"]:
        rec = promo(t["promo"]["name"], t["promo"]["units"], t["promo"]["fx"], "TRADITION", special=True, help_text=history(t["name"]))
        new_buildings.append(dict(kind="tradition", name=t["name"], tech=t["tech"], obsolete=t["obsolete"], promo=rec["id"],
                                  why=t["why"], hist=history(t["name"])))
    for d in DESIGN["doctrines"]:
        gw = promo(d["gateway"], d["units"], [], "DOCTRINE", special=True,
                   help_text=f"Doctrine - {d['name']}: unlocks the {d['line'][0]['n'].rsplit(' ', 1)[0]} line.")
        last = gw
        for p in d["line"]:
            last = promo(p["n"], d["units"], p["fx"], "DOCTRINE", ors=[last["id"]], help_text=history(d["name"]))
        new_buildings.append(dict(kind="doctrine", name=d["name"], tech=d["tech"], obsolete=d["obsolete"], promo=gw["id"],
                                  why=d["why"], hist=history(d["name"])))
    for r in DESIGN["religion_lines"]:
        rel = f"RELIGION_{slug(r['rel'])}"
        a = promo(r["a"]["n"], ALL_COMBAT, r["a"]["fx"], "RELIGION", religion=rel, help_text=r["h"])
        promo(r["b"]["n"], ALL_COMBAT, r["b"]["fx"], "RELIGION", religion=rel, ors=[a["id"]], help_text=r["h"])
    # civilian promotions: no unit combat types (civilians have none), granted by the Python hook instead (see step_civilians)
    for c in DESIGN.get("civilians", []):
        rec = promo(c["n"], [], c["fx"], "CIVILIAN", special=True, help_text=c["h"])
        rec["civ"] = c
    # resource + building promotions: also granted by the hook (a building has only one <FreePromotion>, and no tag
    # can ask for a resource)
    for rs in DESIGN.get("resources", []):
        rec = promo(rs["n"], rs["units"], rs["fx"], "RESOURCE", special=True, help_text=resource_help(rs))
        rec["res"] = rs
    # the temporary promotion our fear detriment applies to nearby enemies
    promo("Terrified", LAND + ["HELICOPTER"], ["-10% strength"], "TEMP", temporary=True,
          help_text="Shaken by a terrifying enemy nearby.")

    # expand "*_TEMPLE"-style wildcards to every regular building class with that suffix not already assigned
    for key in [k for k in grants if k.startswith("*_")]:
        pid = grants.pop(key)
        for cls, kind in class_kind.items():
            if kind == "regular" and cls.endswith(key[1:]) and cls not in grants:
                grants[cls] = pid


# ------------------------------------------------------------------------------------------------ build steps
def step_copy():
    print("copy: Realism -> RI-mod …")
    r = subprocess.run(["robocopy", str(RI), str(REPO), "/E", "/XD", ".svn", "/NFL", "/NDL", "/NJH", "/NJS", "/NP",
                        "/MT:16", "/R:1", "/W:1"], capture_output=True, text=True)
    if r.returncode >= 8:
        raise SystemExit(f"robocopy failed ({r.returncode}): {r.stdout[-500:]}{r.stderr[-500:]}")
    try:
        con = sqlite3.connect(f"file:{RI / '.svn' / 'wc.db'}?mode=ro", uri=True)
        rev = con.execute("SELECT MAX(revision) FROM NODES").fetchone()[0]
        root = con.execute("SELECT root FROM REPOSITORY").fetchone()[0]
        (REPO / "RI_REVISION.txt").write_text(f"Realism Invictus SVN revision {rev}\n{root}\n", encoding="utf-8")
        print(f"copy: done (RI revision {rev})")
    except sqlite3.Error as err:
        warnings.append(f"couldn't read RI's SVN revision: {err}")


def restore_patched():
    for rel in PATCHED:
        shutil.copy2(RI / rel, REPO / rel)


def step_mod_name():
    t = read("Assets/Python/Components/CvModName.py")
    t = t.replace('modName = "Realism"', f'modName = "{MOD_NAME}"').replace('displayName = "Realism"', f'displayName = "{MOD_NAME}"')
    write("Assets/Python/Components/CvModName.py", t)
    write("Assets/XML/Art/CIV4ArtDefines_Misc.xml", read("Assets/XML/Art/CIV4ArtDefines_Misc.xml").replace("Mods/Realism/", f"Mods/{MOD_NAME}/"))
    if (REPO / "Realism.ini").exists():
        shutil.copy2(REPO / "Realism.ini", REPO / f"{MOD_NAME}.ini")
    # RI's scenarios name their mod in the header (ModPath=Realism); the game only opens a scenario inside that mod
    scenarios = [rel for rel in PATCHED if rel.endswith(".CivBeyondSwordWBSave")]
    for rel in scenarios:
        t, n = re.subn(r"^([ \t]*ModPath=)Realism(\r?)$", rf"\g<1>{MOD_NAME}\g<2>", read(rel), flags=re.M)
        if n:
            write(rel, t)
        elif not re.search(r"^[ \t]*ModPath=[ \t]*\r?$", t, flags=re.M):  # an empty ModPath already works in any mod
            warnings.append(f"{rel}: ModPath names another mod; not rewritten")
    print(f"mod name: scenarios now point at {MOD_NAME} ({len(scenarios)})")


def scan_buildings():
    """class key → (kind, default building's first prereq tech) from RI's data."""
    cls_text = read("Assets/XML/Buildings/CIV4BuildingClassInfos.xml")
    kind, default = {}, {}
    for m in re.finditer(r"<BuildingClassInfo>.*?</BuildingClassInfo>", cls_text, re.S):
        b = m.group(0)
        key = re.search(r"<Type>BUILDINGCLASS_([^<]+)</Type>", b).group(1)
        g = int(re.search(r"<iMaxGlobalInstances>(-?\d+)", b).group(1))
        p = int(re.search(r"<iMaxPlayerInstances>(-?\d+)", b).group(1))
        kind[key] = "world" if g > 0 else "national" if p > 0 else "regular"
        default[key] = re.search(r"<DefaultBuilding>([^<]+)</DefaultBuilding>", b).group(1)
    tech = {}
    for f in (XML / "Buildings").glob("*BuildingInfos.xml"):
        t = read(f"Assets/XML/Buildings/{f.name}")
        for m in re.finditer(r"<BuildingInfo>.*?</BuildingInfo>", t, re.S):
            b = m.group(0)
            cls = re.search(r"<BuildingClass>BUILDINGCLASS_([^<]+)</BuildingClass>", b).group(1)
            if default.get(cls) == re.search(r"<Type>([^<]+)</Type>", b).group(1):
                tm = re.search(r"<PrereqAndTechs>\s*<TechType>TECH_([^<]+)</TechType>", b)
                tech[cls] = tm.group(1) if tm else None
    return kind, tech


def button(rec):
    return f"{BUTTON_DIR}/{slug(rec['name']).lower()}.dds"


PALETTE = {"WONDER": (150, 110, 30), "TRADITION": (120, 90, 30), "DOCTRINE": (80, 60, 140), "RELIGION": (60, 90, 140),
           "COMBO": (90, 50, 120), "SINGLE": (60, 110, 80), "TEMP": (120, 30, 30)}


def step_placeholder_icons():
    """64×64 placeholder buttons (dark tile, coloured frame per category) until the real icons are made."""
    out = REPO / "Assets" / BUTTON_DIR
    out.mkdir(parents=True, exist_ok=True)
    made = 0
    for rec in promos:
        path = out / Path(button(rec)).name
        src = REPO / "src" / "icons" / (Path(button(rec)).stem + ".dds")
        if src.exists():  # a finished icon wins over the placeholder
            shutil.copy2(src, path)
            continue
        h = sum(map(ord, rec["cat"]))
        col = PALETTE.get(rec["cat"], (40 + h * 37 % 120, 70 + h * 53 % 110, 50 + h * 29 % 120))
        px = []
        for y in range(64):
            for x in range(64):
                edge = min(x, y, 63 - x, 63 - y)
                px.append((*col, 255) if edge < 4 else (24, 22, 18, 255) if edge > 6 else (*(c // 2 for c in col), 255))
        dds.write_bgra(path, 64, 64, px)
        made += 1
    print(f"icons: {made} placeholder buttons")


def render_promotion(template, rec):
    b = template
    b = set_tag(b, "Type", rec["id"])
    b = set_tag(b, "Description", f"TXT_KEY_{rec['id']}")
    if rec["help"]:
        b = b.replace(f"<Description>TXT_KEY_{rec['id']}</Description>",
                      f"<Description>TXT_KEY_{rec['id']}</Description>\n\t\t\t<Help>TXT_KEY_{rec['id']}_HELP</Help>", 1)
    b = set_tag(b, "PromotionPrereq", rec["prereq"] or "NONE")
    for i in range(3):
        b = set_tag(b, f"PromotionPrereqOr{i + 1}", rec["ors"][i] if i < len(rec["ors"]) else "NONE")
    b = set_tag(b, "TechPrereq", f"TECH_{rec['tech']}" if rec["tech"] else "NONE")
    b = set_tag(b, "StateReligionPrereq", rec["religion"] or "NONE")
    b = set_tag(b, "bSpecial", int(rec["special"]))
    b = set_tag(b, "bTemporary", int(rec["temporary"]))
    b = set_tag(b, "iPowerModifier", 0 if rec["temporary"] or rec["cat"] == "CIVILIAN" else 5)
    eff = rec["effects"]
    for tag in SCALARS:
        b = set_tag(b, tag, eff["scalars"].get(tag, 0))
    for tag, (item, key, val) in LISTS.items():
        b = set_list(b, tag, items(item, eff["lists"][tag], key, val))
    b = set_list(b, "UnitCombats", items("UnitCombat", [(f"UNITCOMBAT_{u}", 1) for u in rec["units"]], "UnitCombatType", "bUnitCombat"))
    extra = "".join(f"\n\t\t\t<{t}>{eff[t]}</{t}>" for t in ("AidType", "DetrimentType") if eff[t])
    b = b.replace("</UnitCombats>", "</UnitCombats>" + extra, 1)
    b = set_tag(b, "Button", button(rec))
    return b


def step_promotions():
    rel = "Assets/XML/Units/CIV4PromotionInfos.xml"
    t = read(rel)
    s, e = block(t, "PromotionInfo", "PROMOTION_MELEE_TRADITION")
    template = t[s:e]
    new = "".join("\t\t" + render_promotion(template, r) + "\n" for r in promos)
    end = t.rindex("</PromotionInfos>")
    write(rel, t[:end].rstrip("\t") + new + "\t" + t[end:])
    print(f"promotions: {len(promos)} added")


def step_building_promotions():
    hit, kept = 0, []
    for f in sorted((XML / "Buildings").glob("*BuildingInfos.xml")):
        rel = f"Assets/XML/Buildings/{f.name}"
        t = read(rel)

        def patch(m):
            nonlocal hit
            b = m.group(0)
            cls = re.search(r"<BuildingClass>BUILDINGCLASS_([^<]+)</BuildingClass>", b).group(1)
            if cls not in grants:
                return b
            cur = re.search(r"<FreePromotion>([^<]*)</FreePromotion>", b).group(1)
            if cur and cur != "NONE":
                kept.append(f"{re.search(r'<Type>([^<]+)</Type>', b).group(1)} keeps RI's {cur}")
                return b
            hit += 1
            return set_tag(b, "FreePromotion", grants[cls])

        write(rel, re.sub(r"<BuildingInfo>.*?</BuildingInfo>", patch, t, flags=re.S))
    warnings.extend(kept)
    print(f"buildings: FreePromotion set on {hit} buildings ({len(grants)} classes); {len(kept)} keep RI's own promotion")


def step_traditions_doctrines():
    cls_rel = "Assets/XML/Buildings/CIV4BuildingClassInfos.xml"
    nat_rel, wor_rel = "Assets/XML/Buildings/National_Wonders_CIV4BuildingInfos.xml", "Assets/XML/Buildings/World_Wonders_CIV4BuildingInfos.xml"
    ct, nt, wt = read(cls_rel), read(nat_rel), read(wor_rel)
    tpl = {
        "tradition": (ct[slice(*block(ct, "BuildingClassInfo", "BUILDINGCLASS_MELEE_TRADITION"))],
                      ct[slice(*block(ct, "BuildingClassInfo", "BUILDINGCLASS_MELEE_TRADITION_EFFECT"))],
                      nt[slice(*block(nt, "BuildingInfo", "BUILDING_MELEE_TRADITION"))],
                      nt[slice(*block(nt, "BuildingInfo", "BUILDING_MELEE_TRADITION_EFFECT"))]),
        "doctrine": (ct[slice(*block(ct, "BuildingClassInfo", "BUILDINGCLASS_DOCTRINE_CHIVALRY"))],
                     ct[slice(*block(ct, "BuildingClassInfo", "BUILDINGCLASS_DOCTRINE_CHIVALRY_EFFECT"))],
                     wt[slice(*block(wt, "BuildingInfo", "BUILDING_CHIVALRY"))],
                     wt[slice(*block(wt, "BuildingInfo", "BUILDING_CHIVALRY_EFFECT"))]),
    }
    add_cls, add_nat, add_wor, gg = [], [], [], []
    for nb in new_buildings:
        c_main, c_eff, b_main, b_eff = tpl[nb["kind"]]
        key = f"RIMOD_{nb['kind'].upper()}_{slug(nb['name'])}"
        nb.update(cls=f"BUILDINGCLASS_{key}", bld=f"BUILDING_{key}", eff_cls=f"BUILDINGCLASS_{key}_EFFECT", eff_bld=f"BUILDING_{key}_EFFECT")
        for c_tpl, cls, bld in ((c_main, nb["cls"], nb["bld"]), (c_eff, nb["eff_cls"], nb["eff_bld"])):
            c = set_tag(set_tag(set_tag(c_tpl, "Type", cls), "Description", f"TXT_KEY_{bld}"), "DefaultBuilding", bld)
            add_cls.append(c)
        techs = "".join(f"\n\t\t\t\t<TechType>TECH_{nb['tech']}</TechType>") if nb["tech"] else ""
        for b_tpl, cls, bld, free_b, free_p in ((b_main, nb["cls"], nb["bld"], nb["eff_cls"], "NONE"),
                                                (b_eff, nb["eff_cls"], nb["eff_bld"], "NONE", nb["promo"])):
            b = set_tag(b_tpl, "BuildingClass", cls)
            b = set_tag(b, "Type", bld)
            b = set_tag(b, "Description", f"TXT_KEY_{bld}")
            b = set_tag(b, "Civilopedia", f"TXT_KEY_{nb['bld']}_PEDIA")
            b = set_tag(b, "Strategy", f"TXT_KEY_{nb['bld']}_STRATEGY")
            b = set_tag(b, "MovieDefineTag", "NONE")
            b = set_list(b, "PrereqAndTechs", techs.replace("\n\t\t\t\t", "\n\t\t\t\t") if bld == nb["bld"] else "")
            b = set_tag(b, "ObsoleteTech", f"TECH_{nb['obsolete']}" if nb["obsolete"] and bld == nb["bld"] else "NONE")
            b = set_tag(b, "FreeBuilding", free_b)
            b = set_tag(b, "FreePromotion", free_p)
            (add_nat if nb["kind"] == "tradition" else add_wor).append(b)
        gg.append(nb["bld"])

    def append(text, close, blocks):
        end = text.rindex(close)
        return text[:end].rstrip("\t") + "".join("\t\t" + b + "\n" for b in blocks) + "\t" + text[end:]

    write(cls_rel, append(ct, "</BuildingClassInfos>", add_cls))
    write(nat_rel, append(nt, "</BuildingInfos>", add_nat))
    write(wor_rel, append(wt, "</BuildingInfos>", add_wor))

    # every Great General (all civ variants) can found the new traditions and doctrines
    rel = "Assets/XML/Units/TR_GreatPerson_CIV4UnitInfos.xml"
    t = read(rel)
    pat = re.compile(r"\n(\t*)<Building>\s*<BuildingType>BUILDING_MELEE_TRADITION</BuildingType>\s*<bBuilding>1</bBuilding>\s*</Building>")

    def add_gg(m):
        ind = m.group(1)
        return m.group(0) + "".join(f"\n{ind}<Building>\n{ind}\t<BuildingType>{b}</BuildingType>\n{ind}\t<bBuilding>1</bBuilding>\n{ind}</Building>" for b in gg)

    t, n = pat.subn(add_gg, t)
    write(rel, t)
    print(f"traditions/doctrines: {len(new_buildings)} added (+ effect buildings), offered by {n} Great General units")


def step_detriment():
    rel = "Assets/XML/Units/CIV4DetrimentInfos.xml"
    t = read(rel)
    s, e = block(t, "DetrimentInfo", "DETRIMENT_FEAR")
    b = set_tag(set_tag(t[s:e], "Type", "DETRIMENT_RIMOD_TERROR"), "Description", "TXT_KEY_DETRIMENT_RIMOD_TERROR")
    b = re.sub(r"<Promotions>.*?</Promotions>", f"<Promotions>\n\t\t\t\t<PromotionType>{by_name['Terrified']['id']}</PromotionType>\n\t\t\t</Promotions>", b, flags=re.S)
    end = t.rindex("</DetrimentInfos>")
    write(rel, t[:end].rstrip("\t") + "\t\t" + b + "\n\t" + t[end:])
    print("detriments: DETRIMENT_RIMOD_TERROR added")


def step_text():
    entries = []

    def add(tag, text):
        entries.append(f"\t<TEXT>\n\t\t<Tag>{tag}</Tag>\n\t\t<English>{xml_escape(text)}</English>\n\t</TEXT>\n")

    for r in promos:
        add(f"TXT_KEY_{r['id']}", r["name"])
        if r["help"]:
            add(f"TXT_KEY_{r['id']}_HELP", r["help"])
    for nb in new_buildings:
        label = f"Doctrine - {nb['name']}" if nb["kind"] == "doctrine" else nb["name"]
        promo_name = next(p["name"] for p in promos if p["id"] == nb["promo"])
        add(f"TXT_KEY_{nb['bld']}", label)
        add(f"TXT_KEY_{nb['eff_bld']}", f"{nb['name']} ({promo_name})")
        add(f"TXT_KEY_{nb['bld']}_PEDIA", f"{nb['hist'] or ''} {nb['why']}".strip())
        if nb["kind"] == "doctrine":
            add(f"TXT_KEY_{nb['bld']}_STRATEGY", f"Doctrines are founded by Great Generals and can be founded only once per game. "
                                                  f"Units trained afterwards receive {promo_name}, which opens a line of promotions bought with experience.")
        else:
            add(f"TXT_KEY_{nb['bld']}_STRATEGY", f"Traditions are founded by Great Generals. Every newly trained unit of the right type receives {promo_name}.")
    add("TXT_KEY_DETRIMENT_RIMOD_TERROR", "Terror")
    out = REPO / "Assets" / "XML" / "Text" / "RIMod_Text.xml"
    out.write_bytes(('<?xml version="1.0" encoding="ISO-8859-1"?>\n<!-- RI-mod: generated by tools/build.py from src/design.json -->\n'
                     '<Civ4GameText xmlns="http://www.firaxis.com">\n' + "".join(entries) + "</Civ4GameText>\n").encode("latin-1"))
    print(f"text: {len(entries)} entries")


EVENT_HOOKS = ["onUnitBuilt", "onUnitBuildImprovement", "onUnitSpreadReligionAttempt", "onCityBuilt"]
event_data = {}


def expand(patterns, pool, prefix, exclude=()):
    """'*_TEMPLE' / 'INQUISITOR_*' / 'WORKER' → matching keys of pool (without prefix), sorted."""
    out = []
    for p in patterns:
        rx = re.compile("^" + re.escape(p).replace(r"\*", "[A-Z0-9_]+") + "$")
        hits = sorted(k for k in pool if rx.match(k) and k not in exclude)
        if not hits:
            raise SystemExit(f"events: nothing matches {prefix}{p}")
        out += [prefix + k for k in hits]
    return out


def step_events(class_kind):
    """Civilian and resource promotions: a generated data module + the hooks (src/python), wired into RI's event manager."""
    unit_classes = {t.replace("UNITCLASS_", "") for t in types_in("Assets/XML/Units/CIV4UnitClassInfos.xml", "UNITCLASS_")}
    groups = {g: expand(pats, unit_classes, "UNITCLASS_") for g, pats in DESIGN.get("civilian_groups", {}).items()}
    grants, work, spread, found = [], {}, {}, {}
    for rec in [r for r in promos if r["cat"] == "CIVILIAN"]:
        c = rec["civ"]
        # religion wildcards: every faith's building (shrines are world wonders); not the pagan temple or St Peter's wonder
        bclasses = expand(c["b"], class_kind, "BUILDINGCLASS_", exclude=("PAGAN_TEMPLE", "HOLY_PLACE_ST_PETER_CATHEDRAL"))
        grants.append((rec["id"], bclasses, groups[c["units"]]))
        job = c.get("job") or {}
        if "work" in job:
            work[rec["id"]] = job["work"]
        if "spread" in job:
            spread[rec["id"]] = job["spread"]
        for kind in ("pop", "food", "culture"):
            if kind in job:
                found[rec["id"]] = (kind, job[kind])
        if "building" in job:
            found[rec["id"]] = ("building", f"BUILDINGCLASS_{job['building']}")
    resources = []
    for rec in [r for r in promos if r["cat"] == "RESOURCE"]:
        rs = rec["res"]
        resources.append((rec["id"], expand(rs["b"], class_kind, "BUILDINGCLASS_"), [f"UNITCOMBAT_{u}" for u in rs["units"]],
                          [f"BONUS_{x}" for x in rs["r"]], rs["local"]))
    event_data.update(grants=grants, groups=groups, resources=resources)
    lines = ["## RI-mod: GENERATED by tools/build.py from src/design.json - do not edit.",
             "## (promotion, building classes that give it, unit classes that receive it)", "CIVILIAN = ["]
    lines += [f"\t({p!r}, {b!r}, {u!r})," for p, b, u in grants]
    lines += ["]", "## (promotion, building classes (any), unit combats, resources (any), resource must be on the city's tiles)", "RESOURCE = ["]
    lines += [f"\t({p!r}, {b!r}, {u!r}, {r!r}, {int(loc)})," for p, b, u, r, loc in resources]
    lines += ["]", f"WORK = {work!r}", f"SPREAD = {spread!r}", f"FOUND = {found!r}",
              f"SETTLER_CLASSES = {groups.get('SETTLERS', [])!r}", ""]
    write("Assets/Python/RIModEventData.py", "\r\n".join(lines))
    shutil.copy2(REPO / "src" / "python" / "RIModEvents.py", REPO / "Assets" / "Python" / "RIModEvents.py")

    rel = "Assets/Python/CvEventManager.py"
    t = read(rel)
    t, n = re.subn(r"^(import CvUtil\r?\n)", "\\1import RIModEvents\r\n", t, count=1, flags=re.M)
    if not n:
        raise SystemExit("events: couldn't add the import to CvEventManager.py")
    for hook in EVENT_HOOKS:
        t, n = re.subn(rf"(def {hook}\(self, argsList\):\r?\n(\t+)'[^'\r\n]*'\r?\n)", rf"\1\2RIModEvents.{hook}(argsList)\r\n", t, count=1)
        if not n:
            raise SystemExit(f"events: couldn't hook {hook} in CvEventManager.py")
    write(rel, t)
    print(f"events: {len(grants)} civilian + {len(resources)} resource promotions, hooks: {', '.join(EVENT_HOOKS)}")


def step_leaders():
    """Leader trait swaps from design.json."""
    rel = "Assets/XML/Civilizations/CIV4LeaderHeadInfos.xml"
    t = read(rel)
    traits = types_in("Assets/XML/Civilizations/CIV4TraitInfos.xml", "TRAIT_")
    for c in DESIGN.get("leader_traits", []):
        if f"TRAIT_{c['to']}" not in traits:
            raise SystemExit(f"leaders: no TRAIT_{c['to']}")
        s, e = block(t, "LeaderHeadInfo", f"LEADER_{c['leader']}")
        b = t[s:e]
        nb, n = re.subn(rf"(<TraitType>)TRAIT_{c['from']}(</TraitType>)", rf"\g<1>TRAIT_{c['to']}\g<2>", b)
        if n != 1:
            raise SystemExit(f"leaders: LEADER_{c['leader']} doesn't have TRAIT_{c['from']} exactly once")
        t = t[:s] + nb + t[e:]
        print(f"leaders: {c['leader']} {c['from']} -> {c['to']}")
    write(rel, t)


MAP_LAND = ("isNOfRiver", "isWOfRiver", "RiverNSDirection", "RiverWEDirection", "BonusType", "FeatureType", "TerrainType", "PlotType")
new_maps = []


def step_maps():
    """New scenarios = an RI scenario + the land edits in src/maps/*.json (made by tools/map_patch.py from your
    WorldBuilder export). RI's own scenario files are left as they are."""
    for f in sorted((REPO / "src" / "maps").glob("*.json")):
        patch = json.loads(f.read_text(encoding="utf-8"))
        t = read(patch["base"])  # already pointed at RI-mod by step_mod_name
        nl = "\r\n" if "\r\n" in t else "\n"
        starts = {(int(x), int(y)) for x, y in re.findall(r"StartingX=(\d+), StartingY=(\d+)", t)}

        def apply(m):
            body = m.group(0)
            xy = re.search(r"x=(\d+),y=(\d+)", body)
            key = f"{xy.group(1)},{xy.group(2)}"
            if key not in patch["tiles"]:
                return body
            lines = patch["tiles"][key]
            if "PlotType=3" in lines and ("BeginUnit" in body or "BeginCity" in body or (int(xy.group(1)), int(xy.group(2))) in starts):
                raise SystemExit(f"{f.name}: tile {key} becomes water but has units, a city or a start position in {patch['base']}")
            head, sep, tail = body.partition(f"{nl}\tBegin")  # plot lines come before units/cities
            kept = [ln for ln in head.split(nl) if ln.strip().split("=")[0].split(",")[0] not in MAP_LAND]
            kept[2:2] = ["\t" + ln for ln in lines]  # after "BeginPlot" and "x=..,y=.."
            return nl.join(kept) + sep + tail

        t, n = re.subn(r"BeginPlot\r?\n\tx=\d+,y=\d+\r?\n.*?EndPlot", apply, t, flags=re.S)
        title = patch.get("title", f.stem.replace("_", " "))
        t = re.sub(r"(?m)^(\tDescription=)(.*?)(\r?)$", lambda m: f"{m.group(1)}{m.group(2)} - {title}{m.group(3)}", t, count=1)
        out = str(Path(patch["base"]).parent / f"RI-mod {title}.CivBeyondSwordWBSave")
        write(out, t)
        new_maps.append((out, len(patch["tiles"])))
        print(f"maps: {out} ({len(patch['tiles'])} edited tiles from {patch['source']})")


# ------------------------------------------------------------------------------------------------ validation
def types_in(rel, prefix):
    return set(re.findall(rf"<Type>({prefix}[^<]+)</Type>", read(rel)))


def step_validate():
    import xml.etree.ElementTree as ET
    errors = []
    touched = set(PATCHED) | {"Assets/XML/Text/RIMod_Text.xml"}
    for rel in sorted(touched):
        if rel.endswith(".xml"):
            try:
                ET.fromstring((REPO / rel).read_bytes())
            except ET.ParseError as err:
                errors.append(f"{rel}: not well-formed ({err})")
    promo_types = types_in("Assets/XML/Units/CIV4PromotionInfos.xml", "PROMOTION_")
    techs = types_in("Assets/XML/Technologies/CIV4TechInfos.xml", "TECH_")
    combats = types_in("Assets/XML/BasicInfos/CIV4UnitCombatInfos.xml", "UNITCOMBAT_")
    terrains = types_in("Assets/XML/Terrain/CIV4TerrainInfos.xml", "TERRAIN_")
    features = types_in("Assets/XML/Terrain/CIV4FeatureInfos.xml", "FEATURE_")
    aids = types_in("Assets/XML/Units/CIV4AidInfos.xml", "AID_")
    dets = types_in("Assets/XML/Units/CIV4DetrimentInfos.xml", "DETRIMENT_")
    religions = types_in("Assets/XML/GameInfo/CIV4ReligionInfo.xml", "RELIGION_")
    classes = types_in("Assets/XML/Buildings/CIV4BuildingClassInfos.xml", "BUILDINGCLASS_")
    text = (REPO / "Assets/XML/Text/RIMod_Text.xml").read_bytes().decode("latin-1")
    ids = [r["id"] for r in promos]
    if len(ids) != len(set(ids)):
        errors.append("duplicate promotion ids")
    for r in promos:
        for ref in [r["prereq"], *r["ors"]]:
            if ref and ref not in promo_types:
                errors.append(f"{r['id']}: prerequisite {ref} missing")
        if r["tech"] and f"TECH_{r['tech']}" not in techs:
            errors.append(f"{r['id']}: tech {r['tech']} missing")
        if r["religion"] and r["religion"] not in religions:
            errors.append(f"{r['id']}: religion {r['religion']} missing")
        for u in r["units"]:
            if f"UNITCOMBAT_{u}" not in combats:
                errors.append(f"{r['id']}: unit combat {u} missing")
        e = r["effects"]
        for tag, pairs in e["lists"].items():
            for k, _ in pairs:
                pool = combats if k.startswith("UNITCOMBAT_") else terrains if k.startswith("TERRAIN_") else features if k.startswith("FEATURE_") else {"DOMAIN_SEA"}
                if k not in pool:
                    errors.append(f"{r['id']}: {tag} key {k} missing")
        if e["AidType"] and e["AidType"] not in aids:
            errors.append(f"{r['id']}: aid {e['AidType']} missing")
        if e["DetrimentType"] and e["DetrimentType"] not in dets:
            errors.append(f"{r['id']}: detriment {e['DetrimentType']} missing")
        if f"<Tag>TXT_KEY_{r['id']}</Tag>" not in text:
            errors.append(f"{r['id']}: no text")
        if not (REPO / "Assets" / button(r)).exists():
            errors.append(f"{r['id']}: no button")
    for cls in grants:
        if f"BUILDINGCLASS_{cls}" not in classes:
            errors.append(f"grant to unknown building class {cls}")
    for nb in new_buildings:
        for t in (nb["tech"], nb["obsolete"]):
            if t and f"TECH_{t}" not in techs:
                errors.append(f"{nb['bld']}: tech {t} missing")
    # element order of every generated promotion must follow RI's schema
    schema = (REPO / "Assets/XML/Units/CIV4UnitSchema.xml").read_bytes().decode("latin-1")
    seq_m = re.search(r'<ElementType name="PromotionInfo".*?</ElementType>', schema, re.S)
    order = re.findall(r'<element type="([^"]+)"', seq_m.group(0))
    pt = read("Assets/XML/Units/CIV4PromotionInfos.xml")
    for r in promos:
        s, e2 = block(pt, "PromotionInfo", r["id"])
        tags = re.findall(r"\n\t\t\t<([A-Za-z0-9]+)[ />]", pt[s:e2])
        pos = [order.index(x) for x in tags if x in order]
        if pos != sorted(pos) or len(pos) != len(tags):
            errors.append(f"{r['id']}: element order differs from schema")
            break
    # event hooks: data refers to real types, the Python compiles, and every handler is wired in
    bonuses = types_in("Assets/XML/Terrain/CIV4BonusInfos.xml", "BONUS_")
    for p, bclasses, *_ in event_data.get("grants", []) + event_data.get("resources", []):
        if p not in promo_types:
            errors.append(f"events: {p} missing")
        errors += [f"events: {b} missing" for b in bclasses if b not in classes]
    for p, _, ucombats, rlist, _ in event_data.get("resources", []):
        errors += [f"events: {p}: {x} missing" for x in ucombats + rlist if x not in combats | bonuses]
    for rel in ("Assets/Python/RIModEvents.py", "Assets/Python/RIModEventData.py"):
        try:
            compile((REPO / rel).read_bytes().decode("latin-1"), rel, "exec")
        except SyntaxError as err:
            errors.append(f"{rel}: {err}")
    em = read("Assets/Python/CvEventManager.py")
    errors += [f"events: {h} not hooked" for h in EVENT_HOOKS if f"RIModEvents.{h}(argsList)" not in em]
    print(f"validate: {len(errors)} errors, {len(warnings)} notes")
    for w in warnings:
        print("  note:", w)
    for err in errors[:50]:
        print("  ERROR:", err)
    return not errors


# ------------------------------------------------------------------------------------------------ player package
PACKAGE = "RI-Building-Promotions"
NAME_ONLY = {"Assets/Python/Components/CvModName.py", "Assets/XML/Art/CIV4ArtDefines_Misc.xml"}  # only renamed to RI-mod


def step_package():
    """dist/<PACKAGE>/: an Assets folder players paste into their Realism Invictus folder, plus the install guide and
    the list of files it adds and replaces, zipped. Built from what this build wrote, so it never includes the RI-mod
    rename, scenarios, or anything left over from older builds."""
    rev = re.search(r"revision (\d+)", (REPO / "RI_REVISION.txt").read_text(encoding="utf-8")).group(1)
    dist = REPO / "dist"
    out = dist / PACKAGE
    shutil.rmtree(dist, ignore_errors=True)
    replaced = [rel for rel in PATCHED if rel not in NAME_ONLY and not rel.endswith(".CivBeyondSwordWBSave")
                and (REPO / rel).read_bytes() != (RI / rel).read_bytes()]
    added = ["Assets/XML/Text/RIMod_Text.xml", "Assets/Python/RIModEvents.py", "Assets/Python/RIModEventData.py"]
    buttons = sorted({"Assets/" + button(r) for r in promos})
    for rel in replaced + added + buttons:
        if (RI / rel).exists() and rel not in replaced:
            raise SystemExit(f"package: {rel} would overwrite an RI file")
        (out / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(REPO / rel, out / rel)
    guide = (REPO / "docs" / "INSTALL.md").read_text(encoding="utf-8")
    files = [f"Built for Realism Invictus {RI_VERSION} (SVN revision {rev}).", "",
             f"ADDED ({len(added) + len(buttons)} new files, RI has none of these):"] + [f"  {r}" for r in added] \
        + [f"  {Path(buttons[0]).parent.as_posix()}/  ({len(buttons)} promotion buttons)", "",
           f"REPLACED ({len(replaced)} RI files, back these up if you want to uninstall without reinstalling RI):"] \
        + [f"  {r}" for r in replaced] + [""]
    (out / "INSTALL.txt").write_bytes(guide.replace("\r\n", "\n").replace("\n", "\r\n").encode("utf-8"))  # Notepad-friendly
    (out / "FILES.txt").write_bytes("\r\n".join(files).encode("utf-8"))
    zip_base = dist / f"{PACKAGE}-RI-{RI_VERSION}"
    shutil.make_archive(str(zip_base), "zip", dist, PACKAGE)
    print(f"package: {zip_base.name}.zip ({len(added) + len(buttons)} added, {len(replaced)} replaced files)")


def main():
    if not RI.exists():
        raise SystemExit(f"Realism Invictus not found at {RI}")
    if "--skip-copy" not in sys.argv:
        step_copy()
    restore_patched()
    class_kind, class_tech = scan_buildings()
    collect(class_tech, class_kind)
    step_mod_name()
    step_promotions()
    step_building_promotions()
    step_traditions_doctrines()
    step_detriment()
    step_events(class_kind)
    step_maps()
    step_leaders()
    step_text()
    step_placeholder_icons()
    ok = step_validate()
    if ok and "--package" in sys.argv:
        step_package()
    print("BUILD OK" if ok else "BUILD FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
