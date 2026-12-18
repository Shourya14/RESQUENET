# Palangka Raya documented historical flood images

Two real-event examples from the area shown by the RESQNET road map. This is a curated replay/test dataset, not a ground-truth ML training benchmark and not a feed of current emergencies.

## Use in the updated demo

1. Extract and run the updated RESQNET project using RUN.bat on Windows.
2. Open **Historical Events**.
3. Choose **Add documented incident** to create one source-backed historical record, or **Analyse satellite pair** to create/update the same record with actual pixel-analysis results.
4. Review the incident and its sources before verifying it for simulated dispatch. Repeated imports do not duplicate the historical event.

To test uploads, extract this outer dataset ZIP and upload one of the two `plk-*.zip` input pairs in Satellite Model. Keep the individual pair ZIP intact. The updated app recognizes their SHA-256 hashes. The previous app can also analyse these pairs, but will import individual model candidates instead of the new historical report records.

## Included examples

| Event | Earlier image | Event-period image | Model result |
| --- | --- | --- | --- |
| Palangka Raya flood, September 2021 | 8 August 2021 | 17 September 2021 | 25.4% usable paired pixels; 3 new-water candidates and 1 vegetation/burn-scar candidate |
| Pelabuhan Rambang flood, November 2021 | 6 November 2021 | 21 November 2021 | 0.18% usable paired pixels; insufficient clear pixels; no detections |

The September flood is documented by BNPB and the provincial government. The November report documents a flood at Pelabuhan Rambang on 19 November, with 301 people affected as of 18 November. The satellite acquisition is two days after that report. Neither report supplies a validated per-pixel flood mask. The vegetation/burn-scar model candidate in September is NOT a documented fire and is NOT imported as a confirmed fire incident.

Clouds, shadows and invalid pixels are excluded. A real flood may produce zero optical detections when hidden by clouds. The historical report can still establish the event; the app clearly separates that source evidence from image inference.

## Location and dispatch

Imagery is cropped around 113.9105–113.9400 E, 2.2175–2.1901 S on a 20 m grid. The September incident marker is a representative point within the crop, not a precisely geolocated affected building. The November marker uses OpenStreetMap's Pelabuhan Rambang marina node, not a surveyed inundation boundary. Both caveats appear in the app. No synthetic incident coordinates are presented as verified disaster footprints.

Severity 3 is a demo setting, not an official classification. The September affected population at the representative point is unknown. The app displays Unknown and uses zero only for scoring. Replay dispatch remains simulated.

## Files and provenance

Each input ZIP contains before.tif, after.tif and manifest.json, including scene IDs, acquisition timestamps, calibration and documented-event sources. Each event directory contains RGB previews, a model overlay, detections.geojson, result.json, labelled mask.tif and indices.tif. These labels are predictions, not independent ground truth. Four STAC metadata snapshots are in source-metadata/; catalog.json records hashes and expected model outputs.

Source imagery: Copernicus Sentinel-2 L2A via Element 84 Earth Search / AWS sentinel-cogs. Contains modified Copernicus Sentinel data; free and open access. Reflectance scaling follows the selected assets and provider offset status. Scenes use the original pre-2022 processing baseline; acquisition dates and metadata are retained. Sources for event reports are linked below; report text/photos have not been repackaged.

## Event evidence

- [BNPB, 15 September 2021](https://bnpb.go.id/berita/intensitas-hujan-berkurang-bantu-surutkan-banjir-yang-melanda-empat-kecamatan-di-palangka-raya-): flooding reported in four Palangka Raya districts beginning 10 September.
- [Provincial government, 17 September 2021](https://www.kalteng.go.id/berita/read/1548/gubernur-kalteng-kembali-pantau-banjir-katingan-via-udara): aerial inspection of flooded areas in Palangka Raya and Katingan.
- [Provincial government, 19 November 2021](https://www.kalteng.go.id/berita/read/1714/gubernur-kalteng-tinjau-banjir-di-pelabuhan-rambang-palangka-raya): documented flood and assistance at Pelabuhan Rambang.
- [OpenStreetMap marina node](https://www.openstreetmap.org/node/4227724609): location reference only; not disaster evidence. © OpenStreetMap contributors, ODbL.
