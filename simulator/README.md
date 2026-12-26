# Simulator

One page that shows the Core and the Dock at work: the device in 3D with a live screen, messages to QR codes, the two ways of the Wi-Fi set-up, every
power source, load and fault, heat over time with the hot-room rule, the boards with their heat and copper maps, and waveforms.
Its labels are Turkish.

Open `site/index.html` in a browser. It is one file and needs no network.

**Everything in it is calculated. No hardware has been built or measured.** The heat model is a rough estimate: read its temperatures as a range.
The set-up screens are a proposal. Messages appear in plain words, not in the device's real format.

| File | Content |
| --- | --- |
| `index.src.html`, `findings.html` | The page's frame and texts |
| `model.js`, `power.js`, `guard.js` | Supply and heat model, limits, the heat policy of `hardware/firmware-reference/revd_thermal.h` |
| `screen.js`, `scene.js`, `charts.js`, `waves.js`, `app.js` | Screen, 3D view, charts, waveforms and checks, controls |
| `data/` | Results from the boards' own files: heat and copper maps, waveforms, meshes, pictures |
| `lib/` | Third-party libraries and fonts with their licences (`LICENSES.md`) |

Build: `python3 build.py` writes `site/index.html`. The scripts that calculate `data/` are not in the repository: the Dock's waveforms need
Texas Instruments' model of the TPS62933.

Tests, run in this folder:

```sh
node test_model.js      # against reports/rev-e/dock-paths.txt
node test_power.js
node test_guard.js      # the heat policy in every room: no swinging, light and screen come back
mkdir -p img            # the browser tests need Chromium at /usr/bin/chromium and Playwright: uv run --no-project --with playwright python hot_test.py
python3 hot_test.py     # hot room on the page
python3 setup_test.py   # Wi-Fi set-up with real key presses
python3 scen.py; python3 scen2.py; python3 kb.py
```
