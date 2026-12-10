# Maharashtra Crop Water

Open-source mapping of **cropland, net and gross sown area, and irrigated vs rainfed land** across Maharashtra for the water year **June 2025 – May 2026**, built from open satellite data.

**Phase 1 (current):** statewide maps plus an analysis report. **Phase 2 (if funded as a project):** an interactive dashboard.

Everything here is open: open data (Sentinel-2, Sentinel-1, CHIRPS, ESA WorldCover), open code (Python, xarray, Dask) and open hosting (GitHub Pages).

## Questions

- Where is cropland, and how much of it was sown (net sown area)?
- How many seasons did each field carry (gross sown area, cropping intensity)?
- Which cropland stayed green and wet after the monsoon, meaning it was likely irrigated?
- How did NDVI, NDWI and soil moisture (OPTRAM) in 2025–26 differ from the 2019–2024 baseline?

Consistency rule: **net sown area ≤ cropland area**, while **gross sown area ≥ net sown area** where land carried more than one crop.

## Data

| Variable | Source | Access |
|---|---|---|
| NDVI, NDWI, SWIR (OPTRAM) | Sentinel-2 L2A | [Earth Search STAC](https://earth-search.aws.element84.com/v1) |
| Radar backscatter (Kharif cloud gaps) | Sentinel-1 RTC | [Planetary Computer STAC](https://planetarycomputer.microsoft.com/api/stac/v1) |
| Rainfall | CHIRPS v2.0 daily | [UCSB CHC](https://data.chc.ucsb.edu/products/CHIRPS-2.0/) |
| Cropland base | ESA WorldCover 10 m | Planetary Computer STAC |

## Method (outline) 

1. Cropland mask from WorldCover, refined with the NDVI time series
2. Monthly NDVI, NDWI and OPTRAM soil-moisture index composites, plus CHIRPS monthly rainfall
3. Season detection per pixel → net sown area, gross sown area, cropping intensity
4. Irrigated = green and moist in Rabi or Summer while CHIRPS rainfall is near zero
5. Anomalies (z-scores) against 2019–2024
6. District- and taluka-level summary tables, statewide maps and a written report

See [`docs/PLAN.md`](docs/PLAN.md) for the flowchart, timeline and report outline, and [`docs/METHODS.md`](docs/METHODS.md) for formulas.

## Layout

```
notebooks/   step-by-step notebooks (start with 01)
scripts/     batch scripts for the full-state, tiled run
data/        small outputs (boundaries, village summaries); large rasters go to Releases
maps/        final statewide maps (PNG/PDF)
report/      analysis report
app/         reserved for a Phase 2 dashboard
docs/        methods and notes
```

## Setup

```bash
conda env create -f environment.yml
conda activate mh-crop-water
jupyter lab
```

## Credit

Somdeep Kundu, RuDRA Lab, C-TARA, IIT Bombay. Code is MIT-licensed. Feedback: somdeepkundu@gmail.com
