Latest update: see [route, arrival and satellite UI fixes](FIXES-2026-11-15.md).

# RESQNET — guided dashboard demo

**Start with HOW-TO-USE.md.** This version adds numbered steps, persistent action results, live journey progress and clear arrival requirements. On Windows, stop the older server, run RUN.bat from this new folder, and reload the browser with Ctrl+F5.


This version separates satellite analysis, manual reports and operations. It retains the original C scoring/routing engine and actual Sentinel-2 imagery.

## Run

Requirements: Python 3.10+ and GCC, Clang or Microsoft C compiler. Python 3.11/3.12 is recommended for dependency wheels.

Windows: install Python and a C compiler, extract the entire archive, then double-click `RUN.bat`. For GCC, the launcher recognizes `C:\msys64\ucrt64\bin`. The launcher installs Python requirements in `.venv`.

macOS / Linux:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python server.py
```

Open **http://127.0.0.1:8000** after the terminal prints the URL. Do not open `index.html` directly. Use `python server.py --port 8001` if port 8000 is occupied.

Satellite inference and road routing run locally. Internet access is needed for dependency installation and the background OSM map tiles/fonts. Road geometry, Leaflet, image inputs and inference do not require a map API key. Reports and fleet state live in the browser session; reload/reset clears them. Export records from Resources before closing. Image analysis artifacts are saved under `runs/`.

## New: documented historical emergencies

Open **Historical Events** for two source-backed Palangka Raya flood examples from September and November 2021. Each includes actual local Sentinel-2 image pairs, dates, source links, location precision, and one-click report import. **Analyse satellite pair** creates or updates one historical incident with its model results; repeated analyses do not duplicate the event. Historical cases stay labelled and require review for simulated dispatch.

The September pair has three water candidates and one vegetation-change candidate (25.4% usable paired pixels). The November pair is too cloudy for inference; its incident is supported by the government report. These are real documented events, not validated per-pixel training labels. See `historical-data/READ-ME.md`.

## Try the repaired flows

1. **Manual Reports:** enter a location name and description, select a type, and submit. The incident count increases by one, the map receives a marker, and the incident is scored. Open Incidents to review, verify and dispatch. Reports are accepted outside road coverage, but dispatch refuses locations more than 750 m from a bundled road node.
2. **Satellite Model:** click “Analyse supplied satellite images”. The actual before/after pair returns **five candidate regions: three possible inundation regions and two possible burn scars**. These are automatically added to Incidents, unverified. The tab shows before/after/labelled previews, coordinates and areas; polygons appear on the map. Analysing the identical pair again adds zero duplicate incidents. An invalid upload clears the analysis result and cannot reimport stale detections.
3. **Reroute:** click “Start rerouting demo”, then promptly “Block road ahead”. A real alternate road path appears in purple; closed roads are red and the previous path is grey. Use Pause movement to inspect routes. Selecting any road on the map opens its closure controls. Closures and restoration recalculate all travelling/held units. A unit already on a closed segment holds its exact position until restoration. A disconnected destination also holds the unit. Arrival only happens when the road path is completed. Complete response in Incidents to release the resource.
4. **Guided steps:** the numbered button describes its next action. Units pause after dispatch while you inspect routes and close a road. Step 6 resumes movement; step 7 stays locked until the walkthrough units arrive; step 8 completes their responses. Failed closure/engine actions do not mark a step complete. Your own reports use their separate review/dispatch flow.
5. **Reset:** clears incidents, timers, closures, satellite import history and overlays. In-flight analysis responses from before reset are ignored.

## Satellite test images

` satellite-test-images.zip ` contains the image test pack (also supplied separately). Extract the outer ZIP first, then upload one numbered package:

| Package | Expected candidate regions |
| --- | --- |
| `01-full-scene.zip` | 5: 3 water + 2 burn scar |
| `02-river-crop.zip` | 3 water |
| `03-vegetation-crop.zip` | 1 burn scar |

Each input contains real multispectral `before.tif`, `after.tif` and `manifest.json`. PNGs are viewable previews, not inference inputs. These are historical Copernicus Sentinel-2 acquisitions from **28 July and 23 September 2025**, with provenance and calibration retained. Crops retain original pixel values and georeferencing. Test each package in a fresh session when comparing counts: crops overlap the full scene, and exact-input deduplication does not merge overlapping scenes into real-world events.

## Separate satellite model

`imagery_model.py` runs independently of dispatch and manual reports:

```sh
python imagery_model.py satellite-sample.zip --output runs/standalone
```

It produces `result.json`, `detections.geojson`, before/after/overlay PNGs, a labelled GeoTIFF mask and spectral indices. It is a **deterministic spectral change model**, not a trained neural network. It measures new-water and vegetation/burn-scar candidates using MNDWI, NDVI and dNBR with cloud masking. Burn scars do not establish an active fire. See `MODEL_CARD.md`.

## Road model

`roads.js` contains 778 sampled road vertices with OpenStreetMap geometry obtained via OSRM in the supplied project. The old 16-node straight-line graph and its separate rerouting logic have been removed. C Dijkstra calculates over the bundled geometry; rendering and movement preserve the same road vertices. No straight-line route is substituted when a destination is unreachable. This is an undirected training graph, without one-way/turn restrictions, traffic or operational safety guarantees. Off-road incident access distance is shown in Reroute; arrival means reaching road access.

## Verification

```sh
python -m unittest -v test_engine test_imagery
python -m pip install playwright
python -m playwright install chromium
python -m unittest -v test_browser
```

Browser tests start their own server on port 8765. Set `CHROMIUM_PATH` to use an installed Chromium binary. Tests cover actual C ranking/routing, random graphs against a reference, real image packages, no-change/cloud masks, report creation and verification, satellite deduplication and bad uploads, rerouting, held units, restoration, arrival, completion, reset, and the walkthrough.

Project files: `index.html` (dashboard/rendering), `demo.js` (incident/route lifecycle), `workflow.js` (separate intake tabs), `server.py` (local API), `imagery_model.py` (image inference), `algorithms.c` / `c_engine.py` (C operations). `reference/original_dsa_cp.c` is retained for reference and is not executed.

## Guided dashboard verification

21 checks passed, including C engine tests, imagery, historical imports, manual report flow, rerouting, arrival gating, failure/retry feedback and duplicate demo clicks. Results are in VALIDATION-GUIDED.txt. See test_guidance.py for the new UI cases.
