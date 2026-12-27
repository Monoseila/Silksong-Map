# Silksong Map · Pharloom Atlas

Mapa interativo de Hollow Knight: Silksong para Windows. Explore 3.032 marcadores, acompanhe o progresso e consulte seu save local em modo somente leitura. A interface está em inglês. **Contém spoilers.**

## Como usar

1. Instale o [Python para Windows](https://www.python.org/downloads/windows/) de 64 bits com o inicializador `py` (versão testada do Python 3.11).
2. Baixe o ZIP pelo botão **Code** do GitHub e extraia todos os arquivos.
3. Execute **Setup.bat** uma vez com internet para criar um ambiente local e instalar o leitor de saves.
4. Abra **Start Silksong Map.bat**. Mantenha o terminal aberto durante o uso. Para encerrar, pressione Ctrl+C.

O mapa funciona offline depois da instalação. A conexão com o jogo é opcional. Guarde as pastas `saves` e `backups` ao atualizar. Algumas posições são aproximadas.

## License and credits

[MIT](LICENSE) applies to the original project code. Third-party material retains its own terms. See [source credits](reports/source_audit.md), [indexes](MIT-source.txt), [dictionary](MIT-dictionary.txt), [gates](MIT-gates.txt), [Cinzel](OFL.txt) and [CryptoJS](reader/LICENSE.crypto-js.txt). This is an unofficial fan project, unaffiliated with Team Cherry.

## Quick start

On Windows 10 or 11 x64, install Python 3.11 with the Windows launcher, extract the repository and run **Setup.bat** once while online. Run **Start Silksong Map.bat** to open [the local atlas](http://127.0.0.1:18742). Keep the console open. Stop with Ctrl+C. Run the unit tests with `.venv\Scripts\python.exe -B -m unittest discover -s tests`.

Open one editing tab at a time. A second launcher reuses the server. A stale tab cannot overwrite a newer revision. If you see a save conflict, copy any unsaved notes before reloading. If your browser does not appear, use the local link above. If the port is occupied by an unrelated program, close that program or run `.venv\Scripts\python.exe -B server.py --browser --port 18743` from this folder.

## Game connection

Click **Connect** in the header and grant read-only access. Select the desired slot. The heading shows saved playtime, including time played before you installed the atlas. Open it again for the save percentage, status, last synchronization, scenes visited and saved respawn. The game may write these fields only when it saves. A saved bench can be highlighted if its scene and marker have a verified map match.

Use **Detect & refresh** for another read. **Choose folders manually** opens the Windows folder picker. A manual save folder should contain user1.dat to user4.dat or a numeric profile folder. **Import save** reads a single .dat or JSON snapshot. Select a detected slot to resume monitoring. Steam login is unnecessary.

Automatic checks say **From save** in a popup. Each slot has its own extra manual checks. Disconnect restores your offline checklist and clears the cached summary. Filter settings, personal markers and notes are shared. Use the [connection report](reports/update.md) for supported fields and limitations.

## Location confidence

The [discovery audit](reports/discovery.md) covers Lore, Easter Egg and Miscellaneous. A green dot means **Confirmed** and an amber dot means **Approximate**. Open a marker for its evidence. The check on the lower right still means found. Other categories without a dot have no rating from this pass.

Open the [searchable directory of 148 locations](reports/locais-148.html) or the [CSV](reports/locais-148.csv). Type a code like **P017** into search to open the exact entry and site. Use **Locate** for an available hidden-area reference. The gold ring identifies a measured reveal area.

Try **confirmed lore**, **approximate easter eggs** or **diversos confirmadas** in the search box. The filter counts include shared entries, such as Loam’s treadmill under both Rosary Cache and Easter Egg. Hiding one filter leaves the pin visible if its other filter is on. The selected total and progress count it once. Use **Hide All** and then select a single category to isolate it.

Use **confirmed curveclaw** to open the matching site directly. Use **Next** in its popup to check another position. Some hidden passages include local reveal points measured from the left and bottom of the room. These points show which areas can appear on the map. The entrance can be elsewhere.

The [182-site review](reports/review_182.csv) shows the original positions and current evidence. The [Miscellaneous additions](reports/misc_review.csv) list covers 20 new entries and 43 entries already available under other filters.

## Explore

- A line through a category means all its applicable entries are found. A heading counts hidden children too. Empty categories stay unmarked. Both modes use their own eligible set.
- The bottom label follows the pointer and clears in empty space. Each enabled site has its own pin at every scale. The gold dot on hover shows the reference for a displaced icon. A popup gives the original coordinates when a location needs a reference on the mapped surface.
- Drag to pan. Scroll to zoom toward the pointer. The target button fits Pharloom and its eastern islands. The menu button hides the filters.
- Zoom out to enlarge pins. Use **Settings → Marker size** to scale them from 70% to 150%. This preference stays in the current browser on the same local port. At a distance pins can stack. Click the front pin or zoom in to separate them. Pins are twice their previous width and height at the same setting. They separate fully at 2.15× with the default size and about 3.23× with the 150% setting. Hover over a displaced pin to see a line from its pointed tip to the original location. See [marker performance](reports/markers.md).
- Left-click a marker for details, requirements, status and notes. Right-click an individual pin to toggle it. Checked pins dim. Save checks are read-only.
- Ctrl+Z and Ctrl+Y undo and redo marker changes. These shortcuts leave text editing alone. Press / to search globally. Search itself does not change progress. Choosing a hidden result enables its category and switches to All Content if necessary.
- Search for an item, area, category or room. Use **Next** for alternate sites. One shared entry has one counter even when it has several acquisition points.
- The pin button starts placement. Click a point on the map, then save a personal marker. Edit or delete it from its popup. Settings manages custom category names, default icons, colors and order. Move markers before deleting their category.
- Use the layers button to inspect room outlines without pins. Zoom in and hover a door or exit in that mode for its destination. Settings → Geography switches to Act 3. The SVG sheets open separately in a browser. The [geography report](reports/geography.md) explains entrance references, missing areas and the 302 reviewed locations.
- Open Settings → Achievements to track all 56 manually. Thirty have related map sites. The other 26 stay in the checklist. Neither group changes the game completion estimate.

## Track 100%

**Selected Progress** shows the proportion of found entries across enabled categories in the current mode. It is independent of the viewport. Each mode remembers its filters. Custom entries count only in All Content.

**Click the progress bar** to see the checklist estimate. It is independent of the filters. A mask takes four shards and a spool takes two fragments. Mark Needle upgrades when purchased, not when Pale Oil is picked up. Mark individual pouch and kit upgrades separately. An upgraded tool and its original only earn one point. If Curveclaw is handed in, uncheck it until the replacement is obtained.

Settings selects the rules. Base game has 124 mapped inputs worth 100 points. Sea of Sorrow has 130 mapped inputs worth 106, plus one separate checkbox for Evolved Seafarer Crest at Hatchery Rock. The goal remains 100. You can reach that goal without clearing the entire current filter. The original 100 and the seven expansion points are detailed in the [source audit](reports/source_audit.md). Confirm the percentage, Steel Soul status, ending and time in game.

## Secondary Steel Soul clock

Open Game connection → Steel Soul · process timer to pause detection, resume, adjust or reset. Reset and adjustment require confirmation. Use Adjust to enter time from an existing run. The clock starts at zero and observes the Windows executable name once a second. It is green while stopped and white while running. It includes menus and detects the whole process, including other saves. It cannot distinguish two games with the same executable name. It does not count closed-server time, unknown intervals or sleep. Sampling can miss short periods before the first detection and after the last one. Allow a margin below 30 hours.

## Backups and recovery

- Settings → **Back up** creates a snapshot. **Restore** replaces progress, preferences and timer with a selected snapshot. A pre-restore snapshot is automatic. **Export** makes a portable JSON file. **Import** validates a previously exported file before confirmation and replacement. Keep a copy outside the folder.
- The primary files are `saves/progress.json` and `saves/timer.json`. The app creates them on changes. The most recent previous generations have the .prev extension. A rotating set of up to 60 JSON snapshots lives in `backups/`. This includes the state before the first edit of a session, subsequent edit checkpoints at least 60 seconds apart, timer changes and manual backups.
- If a primary file is unreadable, restart. The service tries a complete pending write, previous version and snapshots. It preserves damaged files if it recovers automatically. If no valid copy remains, stop the console, preserve the entire folder, extract a fresh copy and import your last good export.
- Before updating, export, stop the server and copy **both** saves and backups into the new extracted directory, or import the export. Do not replace your only save folder. Shakra’s 17 duplicate listings merge automatically, retaining checks and notes. Unrecognized IDs remain stored.

## Files and verification

The [rapid zoom report](reports/zoom.md) compares fast wheel input with the [previous performance pass](reports/performance.md). All sites remain searchable when they overlap. When only a few categories are hidden the remaining icons keep their same positions.

[Location list](reports/discovery.csv) · [Rendering audit](reports/rendering.md) · [Design decisions](reports/architecture.md)

Production code is in server.py, game.py, reader/ and frontend/. Optional rebuilds use a separate development Python with json5, NumPy, SciPy, scikit-image, Pillow and Shapely 2. Run `python tools/extract.py` and then `python tools/build.py` in a development copy with network access. Next run `python tools/surfaces.py` to fit the final surfaces and review placements. Run `python tools/discovery.py` to add the reviewed sites and shared filters. Use `python tools/save_rules.py raw.json` to rebuild the local progression index. Run `python tools/print_atlas.py` to regenerate the two reference sheets. The scripts read literal data and measure colors and boundaries from the pinned reference. They do not execute third-party JavaScript. raw.json is an intermediate file and should stay out of the distribution. The map never needs the source capture.

Unofficial personal fan project. Hollow Knight: Silksong, names and game material belong to Team Cherry. See the [source audit](reports/source_audit.md) and included license files for credits.
