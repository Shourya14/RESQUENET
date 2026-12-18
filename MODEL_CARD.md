# Satellite spectral change model

Version: resqnet-spectral-change-1.0. This module was present in the supplied project; the repaired demo exposes it independently with a CLI and dedicated tab, displays its output, and connects its candidates to the incident workflow. No neural network was trained for this repair.

Inputs: two georeferenced, north-up, 10–60 m Sentinel-2 surface-reflectance rasters in supported Indonesian WGS84 UTM zones. Seven bands: blue, green, red, NIR, SWIR1, SWIR2, scene classification. Reflectance must be scaled. GeoTIFF dimensions are limited to 768 pixels per side. The ZIP manifest records observation times, band order, provenance and whether imagery is simulated. Ordinary RGB/JPG/PNG images are not sufficient inputs.

Processing: align before to after; mask invalid/cloud/shadow pixels using scene classification with a one-pixel buffer; calculate MNDWI, NDVI and NBR; classify spectral changes; retain four-connected regions of at least nine pixels. At most 25 regions, largest first, are returned. Less than 10% usable coverage returns insufficient-clear-pixels without detections. Constants are in PARAMS in imagery_model.py.

Outputs: candidate category, geographic polygon/representative point, area, acquisition time, spectral averages and unverified status. The dashboard imports candidates automatically but dispatch requires operator verification. It does not fabricate confidence percentages or claim that burn scars prove active fire.

Limits: seasonal water, harvesting, vegetation changes, shadows and atmospheric differences can resemble disasters. Clouds conceal events. No detections does not prove safety. No accuracy, recall or calibrated probability has been established on a labelled benchmark. The supplied expected counts are regression outputs, not independent disaster ground truth. Historical observation times are retained; this is not live monitoring.

Test data: actual Copernicus Sentinel-2 L2A pixels, accessed through Element 84 Earth Search / AWS sentinel-cogs. Scene IDs S2B_49MHT_20250728_0_L2A and S2A_49MHT_20250923_0_L2A. Free and open Copernicus Sentinel data; contains modified Copernicus Sentinel data. Small packages are georeferenced crops of the same pair.
