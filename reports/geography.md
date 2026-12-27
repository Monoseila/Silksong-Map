# Pharloom • Geography and marker review

This offline edition includes 3,032 tracked entries at 3,694 sites. Use **Layers** to hide pins without changing progress. Zoom in and hover a door or exit to see its destination. Settings switches between the original and Act 3 room layouts. The two SVG sheets in the application folder open independently in a browser. Zoom in to study an area.

See the [current rendering and placement audit](rendering.md) for the final curves, 48 named areas, region detection and all display offsets. The following inventory describes the underlying scene layer.

## What the outlines measure

The build uses the [pinned Pharloom Calculator survey](https://github.com/betorzdev/pharloom-calculator/tree/0b1e8f0d41c7b85eb26e62eb959d09990c2ea46c/kb/data/game) for patch 1.1.33339. Positions use the same 3,795 × 2,237 frame as the markers. The origin is at the upper left. The standalone sheets have a nominal size of 7,590 × 4,474 and remain vector at higher zoom.

The [upstream method](https://github.com/betorzdev/pharloom-calculator/blob/0b1e8f0d41c7b85eb26e62eb959d09990c2ea46c/tools/map-drawn.py) measures occupied map space from the opacity of assembled map pieces, including variants. This makes the source an index of drawn geography. It cannot establish collision surfaces, platform height or whether a route is open. The tracker uses these numerical measurements, fits boundaries between inside and outside samples, closes each contour and checks each footprint on the original grid. It draws its own colors, strokes, labels and transition symbols. The final display uses additional boundary and color measurements detailed in the rendering audit. No game textures, original sheet, MapGenie tiles or raw masks are bundled.

Of 538 sampled records, 537 contribute across both states. Cog_11_Destroyed is tagged dark and excluded. There are 644 rings, including holes and detached parts, with 29,214 vertices across 44 area labels. The initial per-scene polygon check classifies every supplied sample center correctly. The subsequent fitted Bézier paths have sub-pixel differences. That test measures agreement with the index only. Boundary positions between samples and outlines missing from the input remain uncertain. Region colors follow scene assignments, with no invented fills across unmapped gaps. Label positions move to avoid overlap.

The Act switch applies the indexed scene variants. Shared footprints can include multiple substates. Markers remain available across Acts, including ones outside the selected geometry. No story state is read. The surface, memory sequences, many buildings and portions of challenge rooms have incomplete outlines. The [geometry inventory](geometry.json) lists all 82 graph nodes without an indexed footprint, every measured scene and unresolved transitions. Some graph nodes are subdivisions or alternate states.

## Entrances and exits

The survey lists 1,604 directed transitions. We could not project 101 because of missing or inconsistent geometry. Three repeated records collapsed, leaving 1,500 distinct projected endpoints. An additional 47 were farther than eight world units from the nearest occupied sample of their source room. These include open-water triggers beyond the visible boundary of Scourer’s Fort. They are retained in the inventory under **withheldEndpoints**. Eight units is a display quality threshold, independent of game mechanics.

The app can display 1,453 endpoints across both layouts. Of those, 654 pairs have matching reciprocal scene connections and mutually nearest positions within 12 units, without a near tie. The detailed geography view marks paired exits with a light dot, other exits with a hollow dot and doors with a gold diamond. The renderer suppresses off-surface exit dots and draws no inferred travel lines. These measurements cannot establish availability, required skills or a safe Steel Soul route.

## Audit of the original 302 room placements

[Review by row](review_302.csv) gives both sets of coordinates and the supporting source key. [Detailed audit](marker_audit.json) includes alternate entrances, aliases, new records, checklist-only entries and offsets.

| Result | Records | How to interpret the position |
|---|---:|---|
| Wishwall | 30 | Lowercase source keys recovered the board location. |
| Giver site | 32 | Quest or NPC location from the original point index. Six indicate an indoor approach. |
| Projected object | 3 | Native encounter or gate measurement transformed into the world frame. |
| Interior entrance | 159 | Travel to a measured entrance. The interior has no independent footprint here. |
| Memory access | 27 | Entry to the host room of the memory. |
| Arena reference | 1 | The Unravelled arena shares its point with the boss and Silk Heart. |
| Duplicate listing | 17 | Shakra vendor rows merged into their measured sites. Existing checks, history and notes migrate on load or import. |
| Room anchor | 33 | The source room remains the best available world reference. |

All 302 are accounted for. 252 primary positions changed and 17 redundant IDs were retired. No pre-existing non-anchor position moved. Of the reviewed records, 73 also have local references from [normalized scene data](https://github.com/mrtinotano/SilksongCompletionMap/blob/7ca07932f58a4ed4b81e409dfeae4cd59c9e2676/web/data/items.json) or the named pickup and journal indexes. These are percentages from the left and up from the bottom of the scene. Depending on the event, they mark a pickup, NPC, encounter sample or interaction trigger. They are never interpreted as coordinates in an unmeasured world room.

The current map has **36 primary room anchors**. Three new achievements inherit the anchors for Last Judge, Cogwork Dancers and Clover Dancers. Of the 130 completion inputs, 24 lead to entrances, including 17 with a local reference. Completion weights were unchanged.

### Additional position warnings

The separate **offsetReview** list contains 89 primary source points more than eight units from their named footprint. The app preserves their original coordinates, with a separate display reference in 78 cases. See [sites.json](sites.json) for the final check. This can reflect hidden geometry, composites, a different Act or a source error. It does not prove all 89 are incorrect. For the two scoring items affected, Threefold Pin and Voltvessels, the second index projects within 0.061 units of the stored points. This first check applied only to measured primary scenes. The later visual pass reviewed all 3,552 placements.

## Five previously empty categories

The supplied capture includes counts only. These are independently classified records. A matching total does not establish identity with the original list.

| Category | Capture | Included | Evidence and gaps |
|---|---:|---:|---|
| Point of Interest | 12 | 12 | Named landmarks with a measured door or bench, including [Pilgrim’s Rest](https://hollowknight.wiki/w/Mort) and the [Chapel of the Architect](https://hollowknight.wiki/w/Underworks). |
| Achievement | 56 | 30 pins and 26 checklist-only | [PC achievement conditions](https://hollowknight.wiki/w/Achievements_%28Silksong%29). The list in Settings tracks all 56 manually. Pins mark related encounters or objectives. Run conditions, collections and unresolved final events stay off the map. |
| Lore | 93 | 97 | [Lore tablets and scrolls](https://hollowknight.wiki/w/Lore_Tablets_%28Silksong%29). Includes [Needolin locations](https://hollowknight.wiki/w/Needolin_Locations). See the [discovery audit](discovery.md) for evidence and shared filters. |
| Easter Egg | 5 | 6 | [Trobbio’s feigned death](https://hollowknight.wiki/w/Trobbio) is referenced to the arena. Five more interactions are indexed, including the treadmill. |
| Miscellaneous | 153 | 158 | Four [Bellhome interactions](https://hollowknight.wiki/w/Bellhome) share its door and two Shakra call poles use measured positions. Includes 116 shared entries. The source capture gives no definitions for its miscellaneous entries. |

Each mapped achievement has one shared check between the map and the checklist. Achievement checks do not contribute to estimated game completion. Only pins contribute to selected map progress. Captain Blueblood’s journal entry remains excluded because no supported final site was found for bay_treasure_island. The existing boss marker covers an earlier encounter.

## Provenance and reuse

[Pharloom Calculator](https://github.com/betorzdev/pharloom-calculator) credits Albert (betorzdev) and specifies MIT for code only. See MIT-source.txt, MIT-gates.txt and MIT-dictionary.txt. Numerical geographic facts and scene relationships inform this original rendering. The MIT notice does not grant rights to the underlying game artwork. The [wiki overview image](https://hollowknight.wiki/w/File:Silksong_Overview_Map.png) is tagged fair use. The [separate generated asset repository](https://github.com/dakusan/silksong_mods_assets) offered no verified reuse grant for its artwork. Neither is a map layer. [Team Cherry’s FAQ](https://www.teamcherry.com.au/faq) addresses original fan media. No broad permission to republish game assets is assumed.

The Hollow Knight Wiki contributors are credited for the location and achievement information linked above. Normalized names, factual classifications and rewritten hints derived from wiki material are available under [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) where applicable. Silksong and its game world belong to Team Cherry. This local fan companion makes no claim of independent in-game verification or clearance to redistribute third-party assets. See [source audit](source_audit.md) for the full source comparison.

