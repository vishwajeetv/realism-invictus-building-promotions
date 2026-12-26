RI Building Promotions - installing
===================================

A submod for Realism Invictus (Civilization IV: Beyond the Sword): buildings, wonders, Great General traditions
and doctrines give units promotions, workers/settlers/missionaries get better at their jobs, and local resources
combined with buildings train specialised units. No DLL changes; it runs on top of your Realism Invictus.

UNOFFICIAL: this is a fan-made submod. It is not an official Realism Invictus mod, and it isn't made, endorsed or
supported by the Realism Invictus team. Please don't send them bug reports about it. Report problems here:
https://github.com/vishwajeetv/realism-invictus-building-promotions/issues

Which Realism Invictus
----------------------
This package is for Realism Invictus 4.0: the Full, Light and Unpacked installers, or the SVN version named in
FILES.txt. Don't use it with any other version. It replaces a few RI files with patched copies of the 4.0 ones, so on
an older or newer RI it would undo that version's own changes. If RI has been updated since, wait for a matching
package (or build one yourself: see the project README).

Install (one copy-paste)
------------------------
1. Close Civilization IV.
2. Find your Realism Invictus folder: the folder that contains Realism Invictus.ini, usually
   ...\Sid Meier's Civilization IV Beyond the Sword\Beyond the Sword\Mods\Realism Invictus
   (the SVN version's folder is called Realism)
3. Optional, to uninstall later without reinstalling RI: copy the RI files listed under REPLACED in FILES.txt
   somewhere safe (or make a copy of the RI folder's whole Assets\XML and Assets\Python folders).
4. From this package, copy the Assets folder and paste it into the Realism Invictus folder.
   Windows asks about files with the same names: choose "Replace the files in the destination".
5. Clear the game's cache: delete everything inside
   %LOCALAPPDATA%\My Games\Beyond the Sword\cache
   (paste that into File Explorer's address bar)
6. Start Civilization IV and load Realism Invictus as usual. The first start takes longer while the game rebuilds
   its cache.

To check it worked: in a new game, build a Barracks and train an archer or swordsman. It starts with Drilled I.
Hovering over a building, or its Civilopedia page, shows the promotion it gives.

Why some files are replaced
---------------------------
Most of the submod is new files (text, Python, promotion buttons), which never touch RI. Realism Invictus does load
extra XML files next to its own, but only for adding brand-new entries in single-pass lists. This submod also changes
entries RI already has (each building's free promotion, the Great Generals' list of traditions and doctrines), adds
to the promotion list (which RI loads in two passes, so it can't take an extra file), and hooks four events into RI's
event manager. Those changes can only be made in RI's own files, so those files are replaced with patched copies.

Uninstall
---------
Delete the added files listed in FILES.txt and put back the replaced RI files (from your copy in step 3, from the
Realism Invictus download, or "SVN Revert" if you use the SVN checkout). Then clear the cache again (step 5).

Saved games made with the submod need it installed to load.

Credits
-------
Built with Claude Code, based on ideas from Vishwajeet (https://github.com/vishwajeetv).
Realism Invictus by its team (https://www.moddb.com/mods/realism-invictus). Promotion-from-buildings idea inspired by
Caveman2Cosmos. Promotion button emblems were generated with an AI image model and framed in RI's button style.
