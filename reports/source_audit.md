# Phase 1 · Source audit, 20 December 2026

## What the capture establishes

I parsed the entire UTF-8 JSON as inert data. The private working copy (131,295 bytes) matched the supplied file byte for byte by SHA-256, 87B7142AFDFFD14C94BA264E034F4D34D99279BB7B944BDA3D64BDAB83CEACD0. Only an allowlist of category titles, counts and group names is needed in the reference comparison. The capture stays outside the distribution.

The eight root fields contain a title, page, capture date, sanitization statement, mapData, iconManifest, referenceUrls and summary. No captured script or login information is needed. Pharloom is map 812. The 7 groups repeat exactly the same 50 records found by ID. Their locations_count fields sum to **2,253** once, not twice. All 50 category descriptions are null. There are no individual locations, regional polygons, point IDs, point coordinates, location descriptions, or embedded map tiles. The sole lat/lng pair is the startup view. Sections are empty.

The tile set 1516 (v4-dlc) declares JPG levels 8–15 in z/y/x order. At 15 its inclusive bounds are x 16290–16370 and y 16305–16342. Initial zoom 12 and center (0.68470466633124, −0.76968992772692) are consistent with a web tile grid. No marker transform, tile size or client library can be proven from this capture. The atlas references 74 glyphs, 56 marker styles, 73 icons and 55 category mappings, which do not imply additional locations. The observed /api/v1/maps/812/data string is a reference only. No response or authorized public API documentation was supplied. I could not verify MapLibre or the live endpoint. Automated access to [MapGenie](https://mapgenie.io/hollow-knight-silksong/maps/pharloom) was blocked. I did not probe the endpoint, request protected resources or copy atlas art.

## Alternative sources and use

[4isaque4](https://github.com/4isaque4/mapa-silksong) explicitly excludes its map and data from its MIT code license. [RainingChain](https://github.com/RainingChain/silksong-map-data) lists outstanding work and no general license. Neither is a production source. I also reviewed [SilksongCompletionMap](https://github.com/mrtinotano/SilksongCompletionMap), [Silksong Map Tracker](https://github.com/BrentDeGeest/silksong-map-tracker) and [Pharloom Calculator](https://github.com/betorzdev/pharloom-calculator/tree/0b1e8f0d41c7b85eb26e62eb959d09990c2ea46c). The latter offers linked MIT JavaScript modules with 953 scene boxes/anchors, 129 transport and rest pins, 2,289 named coordinate entries including alternatives, 1,528 extra records and 124 pieces. These are overlapping structures, not a count of unique locations. Its credits reserve game assets and text to Team Cherry and credit the wiki under CC BY-SA 3.0. Use the factual indexes in the MIT modules, preserve notices, use original symbols and cartography, and exclude game textures, prose, sprites and third-party tile downloads. This is a private fan companion. No blanket rights to republish Team Cherry material are assumed.

[Team Cherry](https://www.teamcherry.com.au/blog/sos-release/) confirms Sea of Sorrow. The [completion reference](https://hollowknight.wiki/w/Completion_(Silksong)) and [versioned counter](https://github.com/betorzdev/pharloom-calculator/blob/0b1e8f0d41c7b85eb26e62eb959d09990c2ea46c/js/completion.js) agree the current ceiling is 107. Aiming for 100 now admits alternatives. Keep a separate 1.0 rule set. [Windows Steam launch configuration](https://steamdb.info/app/1030300/config/) names Hollow Knight Silksong.exe. Other storefronts are unverified.

## Recommendation before implementation

Build in the 3795 × 2237 local top-left pixel frame shared by the room and point indexes. Draw a zoomable vector atlas from layout and door facts. Distinguish precise placements, interior entrances and approximate room anchors. Preserve every reference filter, even if its source count cannot be matched. Compare counts by category without inferring missing locations from aggregate differences. Use a Windows loopback service with file-based saves and independent process timing. Never use the tracker as proof of the save's percentage.

## Acquisition and attribution addendum

The implementation parses data literals in [Pharloom Calculator](https://github.com/betorzdev/pharloom-calculator/tree/0b1e8f0d41c7b85eb26e62eb959d09990c2ea46c/js) by Albert. MIT-source.txt accompanies those code-derived indexes. The indirect dictionary credit is [Br3zzly and Sai Kishore Komanduri](https://github.com/Br3zzly/silksong-completionist), MIT-dictionary.txt. Official English item names are indexed by that project via [silksong-translator](https://github.com/stradivari96/silksong-translator). Game prose, sprite atlases and tile images are excluded. The original marks and room drawings are generated locally. A marker's source field refers to the corresponding key in spots, map, people, journal or reelbugs. The accuracy field distinguishes room anchors and projected entrances. An empty score is excluded from 100% mode and can include unverified cases.

The second coordinate check and five doors use [mrtinotano's normalized scene facts](https://github.com/mrtinotano/SilksongCompletionMap/blob/7ca07932f58a4ed4b81e409dfeae4cd59c9e2676/web/data/items.json), MIT-gates.txt. Cross-references include [Weavenest Atla](https://hollowknight.wiki/w/Weavenest_Atla), [Far Fields](https://hollowknight.wiki/w/Far_Fields), [Bilewater](https://hollowknight.wiki/w/Bilewater), [The Abyss](https://hollowknight.wiki/w/The_Abyss_(Silksong)), [Wormways](https://hollowknight.wiki/w/Wormways) and [Plasmium Cocoon](https://hollowknight.wiki/w/Plasmium_Cocoon). Wiki contributors retain credit. Adapted factual indexes and wiki-derived material are shared under [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) to the extent applicable. Changes include normalization, point projection, grouping, classification and original brief hints. No license is asserted over Team Cherry's underlying IP. Cinzel is bundled under the SIL Open Font License in OFL.txt.

## Completion rules

| Source of points | Base | Added in Sea of Sorrow |
|---|---:|---:|
| Tool families | 51 | 5 |
| Silk Skills | 6 | 0 |
| Tool Pouch and Crafting Kit upgrades | 8 | 0 |
| Silk Hearts | 3 | 0 |
| Crests and evolution | 6 | 2 |
| Abilities | 7 | 0 |
| Completed masks | 5 | 0 |
| Completed silk spools | 9 | 0 |
| Needle upgrades | 4 | 0 |
| Everbloom | 1 | 0 |
| Total | 100 | 7 |

Counted expansion content comprises Saltpillo, Linecaster, Salt Satchel, Deep Pearl, Trextant, Seafarer Crest and Evolved Seafarer Crest. The [completion list](https://hollowknight.wiki/w/Completion_(Silksong)) and [counter](https://github.com/betorzdev/pharloom-calculator/blob/0b1e8f0d41c7b85eb26e62eb959d09990c2ea46c/js/completion.js) distinguish grouped tools and the extra seven points. [Nintendo Life](https://www.nintendolife.com/guides/hollow-knight-silksong-sea-of-sorrow-seafarer-crest) and [KeenGamer](https://www.keengamer.com/articles/guides/silksong-dlc-how-to-get-the-seafarer-crest/) locate the evolution after the final Captain Blueblood fight. The indexed boss site is the first encounter, so the map does not place that evolution there. All rules are community-verified estimates for version families 1.0 and 1.1. No individual save was loaded.

## Geographic revision

See [Geography and marker review](geography.md) for the second acquisition pass, numerical survey provenance, entrance filtering, remaining room anchors and the independent five-category review.
