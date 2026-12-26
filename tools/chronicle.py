"""Build docs/chronicle: the page on the submod's philosophy and the history behind every building chain.

    python tools/chronicle.py

Words come from src/chronicle.py; names, effects, buildings and techs come from src/design.json, so the page can't
drift from the mod. Also writes design-system.html and cover.html (screenshot it at 1600x900 for cover.jpg).
"""
import html
import json
import re
import sys
import unicodedata
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
import chronicle as text  # noqa: E402

OUT = REPO / "docs" / "chronicle"
D = json.loads((REPO / "src/design.json").read_text(encoding="utf-8"))
CLASSES = {c["k"]: c for c in json.loads((REPO / "docs/plan/classes.json").read_text(encoding="utf-8"))}
TECHS = json.loads((REPO / "docs/plan/techs.json").read_text(encoding="utf-8"))
SITE = "https://vishwajeetv.github.io/realism-invictus-building-promotions/docs/chronicle/"
GITHUB = "https://github.com/vishwajeetv/realism-invictus-building-promotions"
FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
         '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Alegreya+Sans:wght@400;700&family=Grenze:wght@500;600;700&display=swap">')
NAMES = {"HANGING_GARDEN": "Hanging Gardens", "GREAT_DAM": "Great Dam", "NATIONAL_SECURITY": "National Security"}
UNITS = {"ARCHER": "archers", "MELEE": "melee", "GUN": "gunpowder", "SIEGE": "siege", "MOUNTED": "heavy cavalry", "MOUNTED_LIGHT": "light cavalry",
         "RECON": "scouts", "ARMOR": "tanks", "HELICOPTER": "helicopters", "AIR": "aircraft"}
e = html.escape


def slug(name):
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Z0-9]+", "_", s.upper()).strip("_").lower()


def base(name):
    return re.sub(r"\s+[IVX]+$", "", name)


def bname(k):
    if k in NAMES:
        return NAMES[k]
    if k.startswith("*_"):
        return f"any {k[2:].lower()}"
    n = CLASSES[k]["n"]
    return " ".join(w.capitalize() if w.lower() not in ("of", "the") or not i else w.lower() for i, w in enumerate(n.split())) if n.isupper() else n


def bnames(ks):
    out = " or ".join(dict.fromkeys(bname(k) for k in ks))
    return out[0].upper() + out[1:]


def fx(effects):
    return ", ".join(re.sub(r"\s*\((RI [^)]*|fear)\)", "", f).replace("aura: ", "") for f in effects)


def units(us):
    out = [UNITS[u] for u in us if u in UNITS]
    if any(u.startswith("NAVAL") for u in us):
        out.append("ships")
    if len(out) > 8:
        return "almost every unit"
    s = ", ".join(out[:-1]) + (" and " if len(out) > 1 else "") + out[-1]
    return s


def tile(name, kind="", size=None):
    s = slug(base(name))
    if not (OUT / "emblems" / f"{s}.webp").exists():
        raise SystemExit(f"no emblem {s}.webp (run tools/emblems.py)")
    style = f' style="--size:{size}px"' if size else ""
    return f'<span class="tile {kind}"{style}><img src="emblems/{s}.webp" alt="" loading="lazy" width="300" height="300"></span>'


def tiers(promos, first="Free"):
    return '<ul class="tiers">' + "".join(
        f'<li class="tier{" free" if not j else ""}"><b>{e(p["n"])}</b><span>{e(fx(p["fx"]))}{"" if j else f" ({first.lower()} from the building)"}</span></li>'
        for j, p in enumerate(promos)) + "</ul>"


def gate(st):
    k = st.get("gate") or next((CLASSES[b]["tech"] for b in st["b"] if b in CLASSES), "")
    return TECHS[k]["n"] if k in TECHS else ""


def chapter(fam):
    head, intro, hist, caphist = text.FAMILIES[fam["id"]]
    names = [s["name"] for s in fam["stages"]]
    if names != list(hist):
        raise SystemExit(f"{fam['id']}: stages in the text {list(hist)} don't match the design {names}")
    caps = [w for w in D["wonders"] if w.get("cap") == fam["id"]]
    cap = "".join(f'<div class="cap">{tile(w["name"], "wonder", 72)}<div><p><b>{e(bname(w["w"]))}: {e(w["name"])}</b></p><p>{e(caphist)}</p>'
                  f'<p class="quiet">Units trained in this wonder\'s city: {e(fx(w["fx"]))}.</p></div></div>' for w in caps)
    stages = ""
    for i, st in enumerate(fam["stages"]):
        when, story = hist[st["name"]]
        g = gate(st)
        merge = f'<span class="gate">Veterans of the stage before can buy their way in with experience, once you know {e(g)}.</span>' if i and g else ""
        stages += (f'<li class="stage">{tile(st["name"])}<div><p class="when">{e(when)}</p><h4>{e(st["name"])}</h4>'
                   f'<p class="gate"><b>{e(bnames(st["b"]))}</b></p><p>{e(story)}</p>{tiers(st["promos"])}{merge}</div></li>')
    return (f'<article class="chapter" id="{fam["id"].lower()}"><div class="side"><p class="name">{e(re.sub(r" \(.*", "", fam["name"]))}</p><h3>{e(head)}</h3>'
            f'<p>{e(intro)}</p><p class="quiet">For {e(units(fam["units"]))}.</p>{cap}</div><ol class="chain">{stages}</ol></article>')


def page(title, desc, body, css="", script=""):
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">
<meta property="og:image" content="{SITE}cover.jpg"><meta property="og:type" content="website"><meta name="twitter:card" content="summary_large_image">
{FONTS}
<link rel="stylesheet" href="system.css">
<style>{css}</style>
</head>
<body>
{body}
{f"<script>{script}</script>" if script else ""}
</body>
</html>
"""


# ---------------------------------------------------------------------------------------------------- main page
CSS = """
.hero { padding-top: var(--s3); padding-bottom: var(--s5); overflow: clip; }
.notice { font-size: var(--t-small); color: var(--ink-2); max-width: 1240px; }
.hero h1 { max-width: 15ch; margin-top: clamp(28px, 5vw, 64px); }
.hero .lede { margin-top: var(--s2); max-width: 46ch; }
.hero .row { margin-top: var(--s3); }
.ages { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: clamp(6px, 2vw, 30px); align-items: end; margin-top: clamp(20px, 3vw, 40px); }
.ages li { position: relative; }
.ages .tile { --size: 100%; --bevel: clamp(3px, .6vw, 8px); }
.ages li:not(:last-child)::after { content: ""; position: absolute; left: 97%; width: calc(6% + clamp(6px, 2vw, 30px)); top: 34%; height: 9px; z-index: 1;
  background: repeating-linear-gradient(90deg, var(--iron) 0 2px, var(--steel-2) 2px 11px, var(--iron) 11px 13px); border-radius: 5px; }
.ages b { display: block; font: 600 clamp(.82rem, 1.9vw, 1.5rem)/1.1 var(--display); margin-top: 12px; }
.ages span.w { font-size: clamp(.8rem, 1.2vw, 1rem); color: var(--ink-2); line-height: 1.25; display: block; }
@media (min-width: 900px) {
  .hero h1 { margin-top: 40px; font-size: clamp(2.6rem, 5vw, 4.6rem); max-width: 9ch; } .hero .lede { max-width: min(46ch, 35vw); }
  .ages { margin-top: -150px; } .ages li:nth-child(1) { margin-bottom: 0; } .ages li:nth-child(2) { margin-bottom: 44px; } .ages li:nth-child(3) { margin-bottom: 104px; }
  .ages li:nth-child(4) { margin-bottom: 176px; } .ages li:nth-child(5) { margin-bottom: 256px; }
  .ages li:not(:last-child)::after { rotate: -17deg; top: 20%; }
}
.ideas { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 330px), 1fr)); gap: var(--s4) var(--s5); margin-top: var(--s4); }
.ideas h3 { font-size: 1.6rem; margin-bottom: var(--s1); }
.drill { display: grid; grid-template-columns: minmax(0, 4fr) minmax(0, 8fr); gap: var(--s4) var(--s5); align-items: start; margin-top: var(--s4); }
.steps { display: grid; grid-template-columns: repeat(7, minmax(0, 1fr)); gap: 10px; }
.steps li { text-align: center; font-size: .92rem; line-height: 1.2; opacity: .38; }
.steps .tile { --size: 100%; margin-bottom: 8px; }
.steps li.has { opacity: 1; } .steps li.now .tile { outline: 4px solid var(--gold); outline-offset: 3px; }
.sheet { margin-top: var(--s3); padding: var(--s3); border-radius: 10px; background: var(--steel); color: var(--on-light); min-height: 150px; }
.sheet h3 { font-size: 1.5rem; } .sheet ul { margin-top: var(--s1); columns: 2 220px; } .sheet p { margin-top: 6px; }
@media (max-width: 860px) { .drill { grid-template-columns: minmax(0, 1fr); } }
@media (max-width: 560px) { .steps { grid-template-columns: repeat(4, minmax(0, 1fr)); } }
.grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 350px), 1fr)); gap: var(--s5) var(--s4); margin-top: var(--s4); }
.entry { display: grid; grid-template-columns: 84px 1fr; gap: 0 var(--s2); align-content: start; }
.entry h3 { font-size: 1.4rem; } .entry p { margin-top: 6px; } .entry .tiers { grid-column: 1 / -1; }
.grouphead { display: grid; gap: var(--s1); }
footer.band { padding-block: var(--s5); } footer p + p { margin-top: var(--s1); }
"""

JS = """{
const S=__DATA__, $=q=>document.querySelector(q); let at=2, from=2;
const starts=[0,2,4];
function draw(){
  document.querySelectorAll('.pick button').forEach((b,i)=>b.setAttribute('aria-pressed',starts[i]===from));
  document.querySelectorAll('.steps li').forEach((l,i)=>{l.classList.toggle('has',i>=from&&i<=at);l.classList.toggle('now',i===at)});
  const next=S[at+1], c=S[at];
  $('#who').textContent=(at===from?'Fresh recruit: ':'Veteran: ')+c.n;
  $('#has').replaceChildren(...S.slice(from,at+1).map(p=>{const l=document.createElement('li');l.textContent=p.fx;return l}));
  $('#next').textContent=next?'Next with experience: '+next.n+(next.gate?', once you know '+next.gate:'')+'.':'This soldier has reached the top of the chain.';
  $('#up').disabled=!next;
}
document.querySelectorAll('.pick button').forEach((b,i)=>b.onclick=()=>{from=at=starts[i];draw()});
$('#up').onclick=()=>{at++;draw()}; draw();
}"""


def ages():
    fam = D["families"][0]
    short = {"Stockade": "Palisade", "Rampart": "Walls", "Castellan": "Castle", "Bastion": "Fortification", "Bunker": "Bunker"}
    return "".join(f'<li>{tile(s["name"])}<b>{e(short[s["name"]])}</b><span class="w">{e(text.FAMILIES["BASTION"][2][s["name"]][0])}</span></li>' for s in fam["stages"])


def ideas():
    every = [f for fam in D["families"] for s in fam["stages"] for p in s["promos"] for f in p["fx"]] + [f for s in D["singles"] for p in s["promos"] for f in p["fx"]]
    flat = sum(bool(re.search(r"% strength$", f)) for f in every)
    items = [
        ("A city's history should show in its army", "In most strategy games a barracks is a barracks. Here, what you built decides who marches out. A port with a lighthouse and a drydock sends out different sailors from a fishing village, and you can read a city's past in its soldiers' promotions."),
        ("Buildings are the shortcut, experience is the road", "A building gives recruits a head start on its stage of a chain. It never gives the whole chain. The rest is bought with experience, and a veteran who survives long enough can climb every stage without ever seeing the newer building."),
        ("Every promotion needs a reason", "If history can't explain a bonus, it doesn't belong. A tailor makes padded armour, so he protects against splash damage. A cathedral holds relics, so it inspires the units nearby. Neither makes a sword sharper."),
        ("Plain strength is the last resort", f"A bigger number is the least interesting reward. Of the {len(every)} effects in the chains on this page, only {flat} add flat strength. The others change how a unit is used: sight, healing, retreat, terrain, fear, cargo, loyalty."),
        ("The same history is open to everyone", "No chain belongs to one civilization. Your version of a building gives the same promotion as everyone else's, and faith works alike for every religion. What makes armies different is what their cities chose to build."),
        ("Light on the engine", "There are no changes to Realism Invictus's game code, and nothing runs over every unit every turn. The chains are plain data, so the computer players receive and use the same promotions you do."),
    ]
    return "".join(f"<div><h3>{e(h)}</h3><p>{e(p)}</p></div>" for h, p in items)


def main():
    fams = {f["id"]: f for f in D["families"]}
    order = [i for g in text.GROUPS for i in g[2]]
    if sorted(order) != sorted(fams) or set(text.FAMILIES) != set(fams):
        raise SystemExit("groups and families don't match the design")
    singles = {base(s["promos"][0]["n"]): s for s in D["singles"]}
    if set(singles) != set(text.SINGLES) or {c["n"] for c in D["combos"]} != set(text.COMBOS):
        raise SystemExit(f"singles/combos don't match: {set(singles) ^ set(text.SINGLES)}")
    n_stage = sum(len(f["stages"]) for f in fams.values())

    index = "".join(f'<a href="#{i.lower()}">{e(re.sub(r" \(.*", "", fams[i]["name"]))}</a>' for i in order)
    looks = ["weave", "steel", "deep", "steel", "weave"]
    groups = "".join(
        f'<section class="band {look}"><div class="grouphead"><h2>{e(t)}</h2><p class="lede">{e(d)}</p></div>{"".join(chapter(fams[i]) for i in ids)}</section>'
        for (t, d, ids), look in zip(text.GROUPS, looks))
    arms = fams["ARMS"]
    steps, li = [], ""
    for i, st in enumerate(arms["stages"]):
        for j, p in enumerate(st["promos"]):
            steps.append({"n": p["n"], "fx": fx(p["fx"]), "gate": gate(st) if i and not j else ""})
            li += f"<li>{tile(st['name'])}{e(p['n'])}</li>"
    entries = "".join(
        f'<article class="entry">{tile(k, "single", 84)}<div><h3>{e(text.SINGLES[k][0])}</h3><p class="gate"><b>{e(bnames(s["b"]))}</b></p></div>'
        f'<div style="grid-column:1/-1"><p>{e(text.SINGLES[k][1])}</p>{tiers(s["promos"])}</div></article>' for k, s in singles.items())
    combos = "".join(
        f'<article class="entry">{tile(c["n"], "combo", 84)}<div><h3>{e(c["n"])}</h3><p class="gate"><b>{e(" + ".join(c["needs"]))}</b></p>'
        f'<p>{e(text.COMBOS[c["n"]])}</p><p class="quiet">{e(fx(c["fx"]))}</p></div></article>' for c in D["combos"])

    body = f"""<header class="band weave hero">
<p class="notice">Unofficial fan submod for Realism Invictus (Civilization IV: Beyond the Sword). Not made, endorsed or supported by the Realism Invictus team.</p>
<div><h1>Cities make their soldiers</h1>
<p class="lede">RI Building Promotions gives every barracks, forge, harbour and temple a hand in training your army. This is the thinking behind it, and the history behind every chain.</p>
<div class="row"><a class="btn go" href="{GITHUB}/releases/latest">Download the submod</a><a class="btn" href="../plan/">See every promotion</a></div></div>
<ol class="ages" aria-label="The Fortification chain, from palisade to bunker">{ages()}</ol>
</header>
<main>
<section class="band steel" id="philosophy"><h2>What the submod believes</h2><div class="ideas">{ideas()}</div></section>
<section class="band deep" id="how"><h2>Train a soldier</h2>
<div class="drill"><div><p>This is the Cold Steel chain. Choose the building your city has, then spend experience to see how far the soldier can climb.</p>
<p style="margin-top:16px">A lower stage always stops early. Its last tier is the way into the next stage, so veterans and well-equipped recruits end up in the same place by different roads.</p></div>
<div><div class="row pick" role="group" aria-label="Building in the city"><button class="btn" id="b0">Bronze Smith</button><button class="btn" id="b1" aria-pressed="true">Forge</button><button class="btn" id="b2">Blast Furnace</button></div>
<ol class="steps" style="margin-top:24px">{li}</ol>
<div class="sheet" aria-live="polite"><h3 id="who">Fresh recruit: Forged Arms I</h3><ul id="has"><li>{e(steps[2]["fx"])}</li></ul><p id="next">Next with experience: Forged Arms II.</p></div>
<p style="margin-top:16px"><button class="btn go" id="up">Spend experience</button></p></div></div></section>
<nav class="index" aria-label="Building chains">{index}<a href="#single">Single buildings</a><a href="#combined">Combinations</a></nav>
{groups}
<section class="band steel" id="single"><h2>Nineteen buildings with a trade of their own</h2><p class="lede">These have no older or newer version, so each starts a short chain by itself.</p><div class="grid">{entries}</div></section>
<section class="band weave" id="combined"><h2>Where two chains meet</h2><p class="lede">Five promotions can only be bought by units that have learned from two different buildings.</p><div class="grid">{combos}</div></section>
</main>
<footer class="band deep"><p>Built with <a href="https://claude.com/claude-code">Claude Code</a>, based on ideas from Vishwajeet (<a href="https://github.com/vishwajeetv">@vishwajeetv</a>). Inspired by the building promotions in Caveman2Cosmos.</p>
<p>Realism Invictus belongs to its own team. You need <a href="https://www.moddb.com/mods/realism-invictus">Realism Invictus</a> to play this submod. Please report problems with the submod <a href="{GITHUB}/issues">on GitHub</a>, not to them.</p>
<p class="quiet">The gold emblems were painted with an AI image model. <a href="../plan/">Full list of promotions</a>, <a href="{GITHUB}">source code</a>, <a href="design-system.html">design system</a>.</p></footer>"""
    if len(singles) != 19 or len(D["combos"]) != 5:
        raise SystemExit("update the counts in the headings")
    (OUT / "index.html").write_bytes(page("Cities make their soldiers", "The philosophy of RI Building Promotions, an unofficial Realism Invictus submod, and the history behind every building chain.",
                                          body, CSS, JS.replace("__DATA__", json.dumps(steps, ensure_ascii=False).replace("<", "\\u003c"))).encode("utf-8"))

    # ---- the design system, shown with its own parts
    sw = "".join(f'<li><span style="background:var(--{n})"></span><b>{t}</b><p class="quiet">{u}</p></li>' for n, t, u in [
        ("crimson", "Crimson", "The tile's enamel. Main ground."), ("crimson-deep", "Deep crimson", "Quiet sections and the footer."), ("steel", "Steel", "The tile's frame. Ground for long reading."),
        ("gold", "Gold", "What a building gives free, and the one main action."), ("teal", "Teal", "Single-building tiles."), ("amber", "Amber", "Combination tiles."), ("green", "Green", "Wonder tiles.")])
    st = arms["stages"][0]
    ds = f"""<header class="band weave"><p><a href="./">Back to the chronicle</a></p><h1 style="margin-top:24px">Design system</h1>
<p class="lede" style="margin-top:16px">One idea holds it together: the page is made of the mod's own promotion button. Crimson weave, silver bevel, gold emblem.</p></header>
<section class="band steel"><h2>Colour</h2><ul class="sw">{sw}</ul></section>
<section class="band deep"><h2>Type</h2><div class="type"><p style="font:600 var(--t-hero)/1.05 var(--display)">Grenze for titles</p><p class="quiet">Part roman, part blackletter. It sounds historical and stays readable. Used large, never for paragraphs.</p>
<p class="lede">Alegreya Sans for reading</p><p class="quiet">Body text is 18px, with lines under 64 characters. Nothing on the page goes below 13px.</p></div></section>
<section class="band weave"><h2>The tile</h2><p>The same colours mean the same things in the game: crimson for chains, teal for single buildings, amber for combinations, green for wonders.</p>
<div class="row" style="margin-top:24px;gap:20px">{tile("Rampart")}{tile("Trackers", "single")}{tile("Marines", "combo")}{tile("Pharos Navigators", "wonder")}{tile("Rampart", "", 64)}</div></section>
<section class="band steel"><h2>Stage and tiers</h2><p>A filled gold row is free from the building. An outlined row is bought with experience. A chain link joins one stage to the next.</p>
<ol class="chain" style="margin-top:24px">{"".join(f'<li class="stage">{tile(s["name"])}<div><h4>{e(s["name"])}</h4><p class="gate"><b>{e(bnames(s["b"]))}</b></p>{tiers(s["promos"])}</div></li>' for s in arms["stages"][:2])}</ol></section>
<section class="band deep"><h2>Buttons</h2><div class="row" style="margin-top:24px"><a class="btn go" href="#">Main action</a><button class="btn">Other action</button><button class="btn" aria-pressed="true">Chosen</button><button class="btn" disabled>Unavailable</button></div></section>
<section class="band weave"><h2>Rules</h2><ul class="rules"><li>Gold is a signal. If it isn't free or isn't the main action, it isn't gold.</li><li>Emblems always sit on a tile.</li><li>Long reading goes on steel or a flat dark ground, and the weave is for openings.</li><li>Headings make a point. Labels name a thing.</li><li>Everything is visible without scrolling effects, and works with a keyboard.</li></ul></section>"""
    dcss = """.sw{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,160px),1fr));gap:24px;margin-top:24px}.sw span{display:block;height:96px;border-radius:10px;margin-bottom:10px;box-shadow:inset 0 0 0 1px #0003}
.type{display:grid;gap:14px;margin-top:24px}.rules{display:grid;gap:12px;margin-top:24px}.rules li{padding-left:20px;position:relative}.rules li::before{content:"";position:absolute;left:0;top:.55em;width:8px;height:8px;background:var(--steel-2);rotate:45deg}"""
    (OUT / "design-system.html").write_bytes(page("Design system", "The design system of the RI Building Promotions pages.", ds, dcss).encode("utf-8"))
    # ---- cover image: the chain growing toward the viewer
    spots = [(3, 63, 150), (13.5, 52, 215), (28, 38, 300), (45, 20, 410), (68, -2, 540)]
    art = "".join(f'<div style="position:absolute;left:{x}%;top:{y}%;--bevel:{max(5, z // 36)}px">{tile(s["name"], "", z)}</div>'
                  for (x, y, z), s in zip(spots, fams["BASTION"]["stages"]))
    ccss = """body{width:1600px;height:900px;overflow:hidden;position:relative}.weave{position:absolute;inset:0}.weave>*{width:auto;max-width:none;margin:0}
.tile{box-shadow:0 0 0 2px #1c050a,inset 0 0 0 2px #1c050a80,-18px 22px 0 -4px #0005}h1{position:absolute;left:64px;top:64px;font-size:112px;font-weight:700;line-height:.95}
.sub{position:absolute;left:68px;top:300px;font-size:32px;color:var(--on-dark-2)}.by{position:absolute;right:64px;bottom:52px;font-size:30px;text-align:right}"""
    cover = page("Cover", "Cover image", f'''<div class="weave">{art}<h1>RI Building<br>Promotions</h1><p class="sub">Cities make their soldiers</p>
<p class="by">Unofficial submod for Realism Invictus<br>Civilization IV: Beyond the Sword</p></div>''', ccss).replace(' loading="lazy"', "")
    (OUT / "cover.html").write_bytes(cover.encode("utf-8"))
    print(f"chronicle: {len(fams)} chains, {n_stage} stages, {len(singles)} single buildings, {len(D['combos'])} combinations")


if __name__ == "__main__":
    main()
