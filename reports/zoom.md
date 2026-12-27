# Rapid zoom with all markers

All 3,694 placements start on screen as separate click targets. The map retains the original terrain, marker data, filters and saved progress format.

## Results

Chrome 159.0.8154.108 ran headless on this computer at 1920 × 1080, device pixel ratio 1. Each cell shows the 95th percentile and maximum interval between animation callbacks in milliseconds. Smaller values mean shorter waits. The comparison uses the preceding [optimized build](performance.md) and the current build, tested sequentially with fresh temporary profiles.

| Wheel input | Previous, 600 ms start | Current, 600 ms start | Previous, 2 s start | Current, 2 s start |
|---|---:|---:|---:|---:|
| First sweep | 16.5 / 94.6 | 9.7 / 81.6 | 11.0 / 26.6 | 9.0 / 35.0 |
| Repeated zoom | 12.4 / 19.0 | 8.5 / 9.9 | 10.5 / 12.5 | 9.3 / 11.8 |
| Deep zoom | 9.9 / 14.0 | 8.6 / 10.3 | 9.3 / 12.8 | 8.7 / 11.1 |
| Rapid direction changes | 12.3 / 16.5 | 7.9 / 10.0 | 9.4 / 12.2 | 7.9 / 10.3 |

In both current runs, all 864 intervals after the first sweep were below 16.7 ms. The first sweep still had occasional stalls. Its maximum after the two-second wait was higher than in the previous build. Startup times varied considerably across trials. At 1440 × 900 with device pixel ratio 2 and a two-second wait, the current p95 values were 8.0, 8.1, 8.4 and 7.7 ms respectively, with a maximum of 11.6 ms.

## Changes

- During motion, reuse one overview of terrain and up to two recent close-up buffers. Use just one close-up buffer above six million pixels per buffer. Repaint from full vector geometry when motion stops. Release close-up buffers after 2.5 seconds at rest and clear terrain caches when the tab is hidden.
- Prepare icon sizes in short idle batches. Use snapshots of shared icon sheets when available and keep the canvas fallback. Skip redundant resize work and defer text measurement when a pin already covers the label center.
- Skip collision checks in stationary neighborhoods while keeping every marker in the spatial index. Comparing the spacing calculation at 480 zoom values with sets of 3,694, 2,400, 512, 317 and 30 markers gave identical positions.

## Reproduce

From the application folder with Python, Playwright and Chrome installed, run `python -B tests/zoom.py --wide`. Add `--settled` for a two-second delay after the first filter row appears. Replace `--wide` with `--dpi2` for the high-density check. Supply the prior application folder as a positional argument to run that version. The optional `--trace` instruments the draw stages and can affect timings.

The [test](../tests/zoom.py) sends 108 synthetic wheel events for the initial sweep and 288 per subsequent pattern, one per animation callback. It includes the initial interval. All categories stay enabled. As the camera approaches a region, points outside the viewport leave the display. Camera smoothing follows elapsed time, so peak zoom varies with scheduling. These measurements cover browser callbacks on this machine. Gameplay, physical display refresh and input latency were outside the test.
