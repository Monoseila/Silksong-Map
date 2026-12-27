# Data validation

3,032 unique entries, 3,694 placements, 2,631 distinct XY pairs. 537 vector footprints, 44 original area groups, expanded to 48 display areas in the final pass. 17 duplicate Shakra rows merged. 4 repeated source identities combined (including the two world states of one bench). Alternative sites and co-located objectives share space, not necessarily progress. No duplicate output IDs, coordinates outside the frame, blank names, blank summaries or missing categories. All 130 mapped completion inputs checked against rule totals. An additional off-map point is tracked separately.

**Scope.** All 50 capture categories are present. The five formerly empty filters contain independent records. See [the discovery pass](discovery.md) for the three expanded categories. The table uses filter memberships, including 117 existing records shared across filters. Counts include separate encounters, sources with different taxonomies and new filters, so subtracting the two aggregate totals would misstate coverage. No marker-by-marker comparison to MapGenie is possible. Missing or unmatched content includes some lore, global achievement conditions without a physical site, Easter eggs, two unmatched Plasmium Cocoon sites, some vendors and Act-specific entries. Some contents are filed differently, such as Rosary Caches, Needle Upgrades and Bell Shrines.

**Cross-check.** I compared 71 unique scene/category matches against SilksongCompletionMap. Projecting the normalized horizontal coordinate into room width and inverting the vertical coordinate produced a median deviation of 0.037 map pixels and maximum 3.054. Five Weavenest entrances and the red quill pickup use that transform. The other Needolin checks can be unrelated interactions. Three cocoon rooms use Winged Lifeseed habitat records corroborated by the wiki. No Gamorga cocoon point was assumed.

**Placement.** See [rendering.md](rendering.md) for the later display-reference audit. 36 primary room anchors, including 0 completion entries. These use a source room center or interior anchor. See marker_audit.json for the 302 reviewed records. Interior entrances, memory access points, achievement sites and related landmarks mark approaches or encounters. Regions are assigned from source area tags, room branches and containing bounds. They can disagree on borders or in subareas. The Act switch changes mapped room variants. Contours represent mapped footprints. They omit platform collision and traversal conditions. Names use English fields and category labels for unnamed objects. Short factual hints replace unavailable or copyrighted prose. Optional art and exhaustive requirements are unavailable. No in-game visual sweep or independent English string comparison for every record was possible.

## Reference comparison

| Group | Category | Capture | Imported | Difference |
|---|---|---:|---:|---:|
| Points of Interest | Bellway Station | 12 | 12 | 0 |
| Points of Interest | Bench | 101 | 94 | -7 |
| Points of Interest | NPC | 155 | 152 | -3 |
| Points of Interest | Plasmium Cocoon | 5 | 3 | -2 |
| Points of Interest | Point of Interest | 12 | 12 | 0 |
| Points of Interest | Vendor | 26 | 28 | 2 |
| Points of Interest | Ventrica Station | 7 | 8 | 1 |
| Points of Interest | Void Mass | 46 | 46 | 0 |
| Points of Interest | Bell Shrine | — | 6 | — |
| Points of Interest | Flea Caravan | — | 4 | — |
| Points of Interest | Seaswimmer | — | 10 | — |
| Points of Interest | Lift | — | 7 | — |
| Points of Interest | Wishwall | — | 4 | — |
| Collectibles | Arcane Egg | 1 | 1 | 0 |
| Collectibles | Bone Scroll | 5 | 5 | 0 |
| Collectibles | Choral Commandment | 5 | 5 | 0 |
| Collectibles | Lost Flea | 30 | 30 | 0 |
| Collectibles | Mask Shard | 20 | 20 | 0 |
| Collectibles | Memento | 14 | 8 | -6 |
| Collectibles | Memory Locket | 23 | 23 | 0 |
| Collectibles | Psalm Cylinder | 7 | 7 | 0 |
| Collectibles | Rune Harp | 3 | 3 | 0 |
| Collectibles | Silk Heart | 3 | 3 | 0 |
| Collectibles | Spool Fragment | 18 | 18 | 0 |
| Collectibles | Weaver Effigy | 3 | 3 | 0 |
| Collectibles | Reelbug | 60 | 60 | 0 |
| Collectibles | Old Heart | — | 4 | — |
| Collectibles | Melody | — | 3 | — |
| Collectibles | Bellhome Furnishing | — | 8 | — |
| Items | Area Map | 35 | 34 | -1 |
| Items | Craftmetal | 8 | 8 | 0 |
| Items | Pale Oil | 3 | 3 | 0 |
| Items | Rosary | 122 | 107 | -15 |
| Items | Rosary String | 38 | 23 | -15 |
| Items | Shard Bundle | 24 | 20 | -4 |
| Items | Shell Shards | 89 | 188 | 99 |
| Items | Silkeater | 11 | 10 | -1 |
| Items | Rosary Cache | — | 218 | — |
| Items | Rosary Necklace | — | 12 | — |
| Items | Mossberry | — | 7 | — |
| Items | Key | — | 12 | — |
| Items | Key Item | — | 10 | — |
| Items | Silk Cocoon | — | 17 | — |
| Equipment | Ability | 11 | 11 | 0 |
| Equipment | Crest | 7 | 7 | 0 |
| Equipment | Silk Skill | 6 | 6 | 0 |
| Equipment | Tool | 62 | 62 | 0 |
| Equipment | Upgrade | 16 | 4 | -12 |
| Equipment | Everbloom | — | 1 | — |
| Equipment | Needle Upgrade | — | 4 | — |
| Equipment | Tool Pouch | — | 4 | — |
| Equipment | Crafting Kit | — | 4 | — |
| Enemies | Arena Battle | 36 | 52 | 16 |
| Enemies | Boss | 53 | 54 | 1 |
| Enemies | Journal Entry | 264 | 264 | 0 |
| Enemies | Enemy Encounter | — | 12 | — |
| Quests | Objective | 22 | 36 | 14 |
| Quests | Quest Item | 84 | 56 | -28 |
| Quests | Wish | 56 | 62 | 6 |
| Quests | Wish Location | — | 36 | — |
| Other | Achievement | 56 | 30 | -26 |
| Other | Breakable Surface | 246 | 319 | 73 |
| Other | Easter Egg | 5 | 6 | +1 |
| Other | Lever | 63 | 101 | 38 |
| Other | Locked Door | 101 | 25 | -76 |
| Other | Lore | 93 | 97 | +4 |
| Other | Miscellaneous | 153 | 158 | +5 |
| Other | Needolin Door | 5 | 5 | 0 |
| Other | Shortcut | 26 | 29 | 3 |
| Other | Silk Wall | 2 | 2 | 0 |
| Other | Pressure Plate | — | 19 | — |
| Other | Gate | — | 38 | — |
| Other | Hidden Passage | — | 225 | — |
| Fishing | Fishing Spot | — | 153 | — |
| Fishing | Fishing Treasure | — | 11 | — |

## Excluded for lack of a usable site or name

[('Journal Entry', 'journal:captain-blueblood', 'Captain Blueblood', 'bay_treasure_island')]

## Overlapping points

Full list in overlaps.json, keyed by coordinate. Distinct objects sharing a room, reward source or arena are retained. Some similar records across indexes may still describe the same visit.
