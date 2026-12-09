# Methods (draft v0.1)

## Period
Water year 2025–26: 1 June 2025 – 31 May 2026. Seasons: Kharif (Jun–Oct), Rabi (Nov–Feb), Summer (Mar–May).
Baseline for anomalies: water years 2019–20 to 2024–25.

## Indices
- NDVI = (NIR − Red) / (NIR + Red)
- NDWI (Gao, vegetation water) = (NIR − SWIR1) / (NIR + SWIR1)
- OPTRAM: STR = (1 − SWIR2)² / (2 · SWIR2), using B12.
  Soil moisture index W = (STR − STR_dry) / (STR_wet − STR_dry), where the dry and wet edges are
  linear in NDVI: STR_dry = i_d + s_d·NDVI, STR_wet = i_w + s_w·NDVI.
  Edges are fitted separately for each agro-climatic zone (9 zones in Maharashtra).

## Preprocessing (Sentinel-2 L2A, Collection 1)
Nodata 0 masked → scale 0.0001, offset −0.1 → SCL cloud mask (classes 3, 8, 9, 10) → monthly median composite.

## Cropland and sown area
- Cropland mask: WorldCover class 40, refined with the NDVI time series.
- Season detection: a season counts if NDVI peaks ≥ 0.4 and rises ≥ 0.2 above its seasonal minimum.
- Net sown = cropland pixels with ≥ 1 season. Gross sown = Σ seasons. Cropping intensity = gross ÷ net.

## Irrigated vs rainfed
Irrigated if a Rabi or Summer season is detected while CHIRPS rainfall for those months is below the
dry-month threshold, with NDWI and the soil moisture index above the rainfed reference. Thresholds are
tuned on ground points (Loni Devkar, Datli, Musalgaon).

## Validation
District net and gross sown area compared against Maharashtra Agriculture Department / DES land-use statistics.

*All thresholds are first guesses and will be calibrated.*
