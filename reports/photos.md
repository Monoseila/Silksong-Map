# Screenshot review · 21 December 2026

The supplied archive contained 95 files. One 4 × 3 image had no readable detail. The review used room contours in 94 images at varying scales. Of those, 62 provided references retained for comparison. Repeated images and multiple markers in one image are counted separately from sites.

- **27 revised display references.** The new point matches a pin tip in the same room, using the shape of the passage, icon type, earlier room observations or a second capture to select a candidate. The original coordinates and earlier display reference are retained.
- **46 comparisons.** The original position stays in place. The popup can show nearby candidates individually. Some are across a wall, mark an adjacent mechanism, or share the same symbol as other points.
- **67 unchanged without a reliable match.** A screenshot of a door cannot resolve several individual objects in an unmapped interior. A view of the correct area may not contain a pin for the target.

All 140 remain approximate. A symbol on a third-party map does not verify an in-game trigger, inscription text or the entrance to a secret. In particular, a question mark can refer to several types of interaction. The new display points are estimates, not game coordinates. Search for a P code and open **Adjusted from screenshot** or **Compare screenshot pins** to locate a reference. The previous point is available for adjusted sites.

## How coordinates were compared

For each crop, match the visible wall pattern against the local vector atlas at multiple scales and translations. Exclude pin pixels where possible. The projected position is the atlas center of the crop plus the offset of the bottom of the pin from the crop center divided by the pixel scale. The local map uses positive Y downwards. Coordinates are rounded to one decimal for comparison. Precision of storage does not indicate accuracy. Contours vary between maps, especially at doorways and across Acts. Artwork and personal files are excluded from the package.

P126 in The Marrow illustrates the cross-check. Two captures put a question mark at (1187.2, 1449.9) and (1186.6, 1449.9). The first gives the higher resolution view. The original point was a room reference. In contrast, four book pins near P114–P116 do not identify which text belongs to which cage, so the three entries retain their previous positions. P072 now points to the book near the south end of the Memorium room. Its title still requires confirmation.

See [all screenshots by filename](capturas.csv), [position comparisons](revisao-fotos.csv) and [the updated index](locais-148.html). The [measurement file](../tools/photo-refs.json) includes pixel samples and prior display positions. After rebuilding the earlier data, run `python -B tools/photos.py` then `node tools/spacing.mjs` from the application directory. The [browser test](../tests/photos.py) checks the comparison controls with a temporary profile.
