# Marker size and zoom

The 3,694 locations now have pointed pins with white symbols on colored backgrounds. The width and height are doubled at every zoom level compared with the first pointed pins. The head grows as you zoom out. A small selection gets larger symbols. **Settings → Marker size** adjusts the size from 70% to 150%.

- In the [overview](../screenshots/Pin-Overview.png) the tip sits on the stored location through 0.5×. Pins can cover one another. The frontmost visible pin takes the click.
- At the default marker size, between 0.5× and 2.15× the pins spread apart. From 2.15× the [close view](../screenshots/Pin-Detail.png) reserves separate space for each head and tip. Above 100% size the thresholds increase proportionally, reaching 0.75× and 3.225× at the maximum. Hover over displaced pins to see their original locations. Each item retains its own progress, notes and search entry.

## Rendering

A WebGL 2 layer uses an icon sheet and a single instanced draw for the visible set. The normal canvas handles devices without support, loss of the graphics context or too many distinct icon styles. The layout interpolates precomputed offsets from the local spacing table. The base coordinates are checked before using the table. Personal additions reuse the known entries when possible. During movement, label placement reuses previously checked stretches of the room. At rest it checks the full labels against vector geometry.

## Pointed pin checks

With the doubled pins, the Full HD test in Chrome 159 at 100% marker size after a two-second wait measured p95 frame intervals of 7.3 ms for repeated zoom, 7.3 ms for deep zoom and 7.2 ms for reversals. The initial sweep peaked at 35.6 ms. The navigation checks compare the actual head width against the previous size at minimum and maximum zoom.

The navigation test checks that overview tips line up with map coordinates, front pins take priority and nearby pins separate when zoomed in. It also checks individual head and tip clicks at high zoom and the 150% size setting. Both the WebGL and Canvas paths passed. A Full HD wheel test on the previous smaller pins with timing instrumentation reported p95 frame intervals of 7.3 ms for repeated zoom, 7.5 ms for deep zoom and 7.2 ms for reversals. The initial sweep had one 32 ms interval.

## Previous circular marker measurements

Chrome 159 headless, NVIDIA RTX 4060, 1920 × 1080, DPR 1, fresh temporary profiles, 2 seconds after the first row appeared. Both builds started with every site visible. The [wheel test](../tests/zoom.py) sends one synthetic event per animation callback. The table reports p95 in milliseconds. Lower is faster.

| Input | Previous frame interval | New frame interval | Previous marker draw CPU | New marker draw CPU |
|---|---:|---:|---:|---:|
| Initial sweep | 12.6 | 8.3 | 3.6 | 0.2 |
| Repeated zoom | 10.5 | 7.2 | 3.2 | 0.2 |
| Deep zoom | 9.3 | 7.3 | 2.8 | 0.1 |
| Direction changes | 10.1 | 7.3 | 3.6 | 0.1 |

The initial sweep still had a 65.6 ms spike, versus 36.4 ms previously. One subsequent interval reached 20.2 ms. The marker CPU figures come from separate instrumented runs. They time submission of drawing commands and exclude GPU completion, layout, labels and screen refresh. Browser callback intervals include scheduling variability. These tests did not run during gameplay.

Run `python -B tests/zoom.py --wide --settled` with Chrome and Playwright installed. Add `--trace` for CPU measurements. Run `python -B tests/navigation.py` with and without `--fallback` to test both rendering paths. After changing default marker positions or spacing, regenerate the table with `node tools/spacing.mjs`.
