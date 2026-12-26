# Playing RI-mod

## 1. Build it (once, and after every Realism Invictus update)

```
cd "…\Beyond the Sword\Mods\RI-mod"
python tools\build.py
```

The build copies Realism Invictus (`Mods\Realism`) into this folder and adds our content. It ends with `BUILD OK`.

## 2. Load it

1. Start **Civilization IV: Beyond the Sword** from Steam.
2. Main menu → **Advanced** → **Load a Mod** → **RI-mod**. The game restarts with the mod.
3. Start a game as usual (single player → play now / custom game).

The first load takes a while because the game builds its XML cache. If an XML error box appears during
loading, note the text (or screenshot it) and fix the build before playing.

## 3. What to look for

**Buttons.** Our promotions use RI's style (gold emblem, silver frame, gold stars for tiers). The tile colour
tells you where a promotion comes from:

| Tile | Source |
|---|---|
| Crimson | a building's stage chain (Fortification, Cold Steel, Harbour Crews…) |
| Teal | a single building's mini-chain (Archery Range, Hunter's Cabin…) |
| Orange | a combination promotion (needs two chains) |
| Green with a gold inner frame | a wonder |
| Purple | a tradition or doctrine (like RI's own) |
| Blue | a state-religion line |
| Slate grey | a civilian promotion |
| Olive gold | a resource + building promotion |

**Buildings train better soldiers.** Build a Barracks, then train an archer, swordsman or musketman: it starts with
**Drilled I**. With experience it can take **Drilled II** and **III**. Hover over a building (or open it in the
Civilopedia) to see which promotion it gives.

**Stages merge upward.** A lower stage stops at its top tier; its next step is the next stage's first tier,
available with XP once you know the tech of that stage's building. Example: a veteran with Bronze Arms II can buy
**Forged Arms I** once you know Metal Casting, even without a Forge. A city with a Forge trains units that start
at Forged Arms I directly.

**Wonders** give a strong promotion to units trained in their city: make a wonder city your elite military
centre.

**Great Generals** can found the new traditions (Seafaring People, Steel Navy, Aviation Pioneers) and the new
doctrines (Shield Wall, Steppe Horse Archers, War Elephants … Air Superiority), next to RI's own.

**State religion.** With a state religion, your units can learn that faith's two promotions with XP (e.g.
Buddhism: Warrior Monks → Mindful Discipline).

**Civilians get better at their jobs.** Workers trained in a city with a Carpenter build 15% faster (Workshop +20%,
Industrial District +25% on top). A settler from a city with a Granary founds a city with +1 population (Smokehouse:
stored food, Palisade: a free palisade, Courthouse: culture). Missionaries from a city with a temple of any faith get
a second chance when a spread fails (cathedral: better odds). Work boats, spies, inquisitors, officials and merchants
have their own. The full list is in the plan page's **Civilians & resources** tab.

**Local resources.** A unit trained in a city with both a building and a resource it uses gets an extra promotion:
Horses + Stable gives **Remount Depot** (cavalry heal even after moving), Gunpowder + Arsenal gives **Grenadiers**,
Citrus + Grocer gives **Lime Juice** to ships. Raw resources (Horses, Fur, Wheat…) must be on the city's own tiles and
connected. Processed goods (Bronze, Steel, Black Powder, Naval Supplies, Fuel…) only need to reach the city. Each
promotion's Civilopedia entry says what it needs.

These two kinds are granted by small Python event hooks (`src/python/RIModEvents.py`), so they appear the moment the
unit is trained; AI players get them too.

**Abilities beyond strength.** Look for auras (inspiring or supporting adjacent units), fear (enemies near the
unit fight worse), reef and fallout immunity, extra cargo, blitz, and fast movement on certain terrain.

## 4. Quick test with the WorldBuilder

1. Start a game, press **Ctrl+W** to open the WorldBuilder.
2. Give a city a Barracks, Walls and Castle; add a few units next to it.
3. Leave the WorldBuilder and train a unit there: it starts with Drilled I, Rampart I and Castellan I.
4. Use the WorldBuilder to give units experience and check the promotion choices and merges.
5. Civilians and resources: give the city a Carpenter and train a Worker (Skilled Labourers); give it a Stable and
   place Horses with a Pasture on one of its tiles, then train a horseman (Remount Depot).
6. If one of these doesn't appear, check `Documents\My Games\Beyond the Sword\Logs\PythonDbg.log` (enable logging in
   `CivilizationIV.ini`: `LoggingEnabled = 1`) for lines starting with `RI-mod events`.

## 5. Your own map edits

The build can turn your own WorldBuilder land edits of an RI scenario into a new scenario (*RI-mod &lt;name&gt;*),
leaving RI's own scenarios as they are:

1. In a game on an RI scenario map, edit the land in the WorldBuilder (Ctrl+W) and save from the WorldBuilder.
   The export lands in `Documents\My Games\Beyond the Sword\Saves\WorldBuilder`.
2. Turn the export into a patch, then rebuild:
   ```
   python tools\map_patch.py "<path to your export>.CivBeyondSwordWBSave" my_map
   python tools\build.py
   ```
   Only the land is taken (hills/peaks/water, terrain, forests and other features, resources, rivers). The turn,
   leaders, culture, units and roads of the running game are left out, and so are tiles the game changed itself
   (a founded city clears its forest).

## 6. If something looks wrong

- Rebuild (`python tools\build.py`) after any change to `src\design.json`.
- If old content seems to stick, delete the game's XML cache folder
  (`%LOCALAPPDATA%\My Games\Beyond the Sword\cache`) and reload the mod.
