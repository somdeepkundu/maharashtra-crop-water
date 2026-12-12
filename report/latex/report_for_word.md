---
title: "Irrigated and rainfed cropland in Maharashtra, water year 2025–26"
subtitle: "Methodology report, Phase 1: mapping cropland, net and gross sown area, and irrigation from open satellite data"
author: "RuDRA Lab, Centre for Technology Alternatives for Rural Areas (C-TARA), Indian Institute of Technology Bombay"
date: "December 2026"
---

# Summary

This study maps where Maharashtra's cropland was irrigated or rainfed in water year 2025–26 (1 June 2025 – 31 May 2026), using only open satellite data and open-source code. Phase 1 delivers statewide maps of cropland, net and gross sown area, cropping intensity, irrigated versus rainfed land, and seasonal anomalies of greenness (NDVI), leaf water (NDWI) and soil moisture (OPTRAM) against a 2019–24 baseline.

The core idea is simple: after the monsoon ends, rainfall alone cannot keep a crop green, so cropland that stays green, wet and moist through the dry Rabi and Summer months is classed as irrigated. In 2025–26 Maharashtra had about **174.7 lakh ha** of cropland, of which **56.1 lakh ha (32%)** was irrigated and 118.6 lakh ha (68%) rainfed; irrigation concentrates in the Nashik–Ahmednagar–Aurangabad belt and along rivers, while most of Vidarbha and Marathwada is rainfed. Rabi leaf water was also higher than in 2019–24 on about 65% of cropland. All numbers are preliminary.

# 1. Study area and period

Maharashtra covers about 3.08 lakh km² across 36 districts, from the humid Konkan coast to semi-arid Marathwada and the cotton and orange belt of Vidarbha (Figure 1). The analysis covers water year 2025–26, split into three cropping seasons (Table 1). Water years 2019–20 to 2024–25, the full Sentinel-2 period, form the baseline for anomalies.

Table: Table 1. Cropping seasons used in the analysis.

| Season | Months | Main water source |
|---|---|---|
| Kharif | June – October | Monsoon rain |
| Rabi | November – February | Residual soil moisture or irrigation |
| Summer | March – May | Almost only irrigation |

The state is processed as 146 tiles of 0.5° × 0.5°; of the 238 tiles in its bounding box, the 92 that fall outside the state are skipped. Three sites with field data are used for calibration and checks: Loni Devkar (Indapur, Pune), Datli and Musalgaon (Sinnar, Nashik), and the VNMKV lysimeter site (Parbhani).

![Figure 1. Study area: Maharashtra's districts, the Sentinel-2 processing tiles inside the state, and the field sites. Boundaries from geoBoundaries [6], for display only; site positions approximate.](figures/fig1_study_area.png){width=100%}

# 2. Data

Every input is free and open (Table 2).

Table: Table 2. Open datasets.

| Dataset | Used for | Resolution | Source |
|---|---|---|---|
| Sentinel-2 L2A [1] | NDVI, NDWI, SWIR for OPTRAM | 20 m, 5-day | Earth Search STAC, GEE |
| Sentinel-1 RTC [10] | Radar fill-in for cloudy Kharif | 10 m, 6–12-day | Planetary Computer |
| CHIRPS v2.0 [2] | Daily rainfall, dry-month test | 0.05°, daily | UCSB CHC |
| ESA WorldCover [11] | Starting cropland mask | 10 m | Planetary Computer, GEE |
| Boundaries [6, 4] | Aggregation and maps | Vector | geoBoundaries, FAO GAUL |
| Field data | Calibration and checks | Points, plots | RuDRA Lab surveys |

Statewide downloads run on the RuDRA Lab server with open Python tools (pystac-client, odc-stac, xarray, Dask, rioxarray, xvec, exactextract). The preliminary result in Section 4 was computed in Google Earth Engine [5].

# 3. Methodology

The method turns a year of satellite images into one label per 20 m pixel: non-cropland, or cropland that is rainfed or irrigated, with its number of seasons (Figure 2).

![Figure 2. Methodology in six stages. Stage 05, irrigated versus rainfed, is the central result.](figures/fig3_methodology.png){width=100%}

## 3.1 Preprocessing

Each Sentinel-2 scene is cleaned in a fixed order: nodata (0) masked, reflectance scaled (× 0.0001, then − 0.1), and clouds, shadow and cirrus removed with the scene classification layer (classes 3, 8, 9, 10). The clean scenes are reduced to one median image per month.

## 3.2 Spectral indices

NDVI measures greenness [7] and NDWI measures water in the leaves [3]:

$$\mathrm{NDVI} = \frac{\rho_{NIR} - \rho_{Red}}{\rho_{NIR} + \rho_{Red}}, \qquad \mathrm{NDWI} = \frac{\rho_{NIR} - \rho_{SWIR1}}{\rho_{NIR} + \rho_{SWIR1}}$$

The optical trapezoid model (OPTRAM) [9] estimates surface soil moisture from SWIR2 (Sentinel-2 band 12) through the transformed reflectance

$$\mathrm{STR} = \frac{(1-\rho_{SWIR2})^2}{2\,\rho_{SWIR2}}$$

Plotted against NDVI, STR forms a trapezoid whose lower (dry) and upper (wet) edges are straight lines in NDVI. The soil moisture index places each pixel between them, from 0 (dry) to 1 (wet):

$$W = \frac{\mathrm{STR} - (i_d + s_d\,\mathrm{NDVI})}{(i_w + s_w\,\mathrm{NDVI}) - (i_d + s_d\,\mathrm{NDVI})}$$

The edge coefficients are fitted separately for each of Maharashtra's nine agro-climatic zones.

## 3.3 Cropland mask

The ESA WorldCover cropland class is the starting point. It is refined with the NDVI time series: a pixel is cropland if it shows a clear seasonal rise and fall, which separates crops from forest (green all year) and barren land (never green).

## 3.4 Seasons, net and gross sown area

Each cropland pixel's monthly NDVI curve is checked for a green-up peak in each season. With pixel area *a* (0.04 ha at 20 m) and *n* seasons per pixel:

$$\mathrm{NSA} = \sum a\,[\,n \ge 1\,], \qquad \mathrm{GSA} = \sum a\,n, \qquad \mathrm{CI} = \frac{\mathrm{GSA}}{\mathrm{NSA}}$$

This guarantees net sown area ≤ cropland area, while gross sown area exceeds net sown area wherever land carried two or three crops.

## 3.5 Irrigated versus rainfed

CHIRPS marks the months when rainfall is too low to sustain a crop. A cropland pixel is *irrigated* when it carries a Rabi or Summer crop through those dry months and its NDWI and *W* stay above the rainfed reference. Cropland sown only in Kharif, or whose post-monsoon crop dries out as rainfall stops, is *rainfed*.

## 3.6 Anomalies

For each season, NDVI, NDWI and *W* in 2025–26 are compared with the 2019–24 baseline as a z-score, then summed to hectares per district and taluka with exact zonal statistics:

$$z = \frac{x_{2025\text{–}26} - \bar{x}_{2019\text{–}24}}{\sigma_{2019\text{–}24}}$$

## 3.7 Decision rules

Table 3 lists the starting thresholds; they will be tuned on the field sites before the statewide run.

Table: Table 3. Decision rules (starting values).

| Output | Rule |
|---|---|
| Cropland | WorldCover cropland, or annual NDVI amplitude ≥ 0.25 with a clear seasonal peak |
| Season present | NDVI peak ≥ 0.4 and rise ≥ 0.2 above that season's minimum |
| Net sown area | Cropland pixel with ≥ 1 season |
| Gross sown area | Seasons per pixel × 0.04 ha |
| Dry month | CHIRPS monthly rainfall below the dry-month threshold (≈ 20 mm, to be tuned) |
| Irrigated | Rabi or Summer season in dry months, with NDWI and W above the rainfed reference |
| Rainfed | Cropland that is not irrigated |
| Anomaly | \|z\| ≥ 1 against 2019–24, per season |

# 4. Preliminary result: Rabi NDWI anomaly

As a first statewide test, the Rabi (November–February) NDWI anomaly was computed in Google Earth Engine at 500 m, with the Sentinel-2 SCL cloud mask, at least three clear scenes per season in every year, and ESA WorldCover cropland (Figure 3, Table 4).

![Figure 3. NDWI anomaly on cropland, Rabi 2025–26 against Rabi 2019–20 to 2024–25.](figures/fig2_ndwi_anomaly.png){width=100%}

Table: Table 4. Share of analysed cropland by anomaly class.

| Class | z-score | Share |
|---|---|---:|
| Much drier | below −1.5 | 5% |
| Drier | −1.5 to −0.5 | 9% |
| Near normal | −0.5 to 0.5 | 20% |
| Wetter | 0.5 to 1.5 | 30% |
| Much wetter | above 1.5 | 35% |

The gain is strongest in Vidarbha: Wardha (mean z = +1.95), Chandrapur (+1.89) and Nagpur (+1.74). Western Maharashtra changed least: Kolhapur (−0.11), Satara (+0.24) and Pune (+0.32), with drier patches around Nashik, Pune and the upper Bhima basin.

This result is preliminary and unvalidated. Higher NDWI can mean more irrigated Rabi area, or a late, wet monsoon that left more soil moisture; the CHIRPS rainfall test and the irrigated-versus-rainfed rules will separate the two. Shares are computed on a 500 m grid, so small fields are blended with their neighbours.

<!-- IRRIGATED_SECTION -->

# 6. Validation

1. **Internal consistency.** In every district, net sown area must not exceed cropland, and gross sown area must not fall below net sown area.
2. **Government statistics.** District net sown, gross cropped and net irrigated area are compared with the latest land-use statistics of the Maharashtra Agriculture Department and the Directorate of Economics and Statistics, reported as R² and percentage difference.
3. **Field data.** Crop and irrigation records from Loni Devkar, Datli and Musalgaon are compared pixel by pixel (overall accuracy and confusion matrix). The VNMKV lysimeter site checks *W* against a known irrigation schedule.

# 7. Expected outputs and timeline

Phase 1 delivers statewide maps (PNG, PDF and GeoTIFF) of cropland, sown area, cropping intensity, irrigated versus rainfed land and seasonal anomalies; district and taluka tables in hectares; and this report extended with results (Figure 4).

![Figure 4. Phase 1 timeline. Setup and the preliminary Rabi NDWI anomaly are done; other dates are targets.](figures/fig4_timeline.png){width=95%}

# 8. Limitations

- **Kharif clouds.** Monsoon cloud leaves gaps in Sentinel-2; Sentinel-1 radar fills them, but Kharif season detection will be less certain than Rabi and Summer.
- **Mixed pixels.** A 20 m pixel can hold several small fields; results are most reliable when summed to taluka and district.
- **Perennial crops.** Sugarcane and orchards stay green all year and are flagged separately using their long green season.
- **Rainfall resolution.** CHIRPS at about 5.5 km cannot resolve local storms.
- **Statistics lag.** Government land-use statistics trail by a few years; validation uses the nearest available year.

# 9. Next step: Phase 2 dashboard

The same open, tiled pipeline can feed an interactive dashboard as a funded project: users pick a district, taluka or village and see irrigated and rainfed area, seasonal greenness, soil moisture and rainfall on a map with a time slider, rerun each water year at low cost.

# Code and data availability

All code, Earth Engine scripts, outputs and figures are public at <https://github.com/somdeepkundu/maharashtra-crop-water>: `gee/` (Earth Engine scripts), `outputs/` (anomaly GeoTIFF and tables), `scripts/` (statewide download and map scripts) and `docs/diagrams/` (Figures 2 and 4, drawn with diagram-design [8]).

# References

1. Drusch, M., et al. (2012). Sentinel-2: ESA's optical high-resolution mission for GMES operational services. *Remote Sensing of Environment*, 120, 25–36. https://doi.org/10.1016/j.rse.2011.11.026
2. Funk, C., et al. (2015). The climate hazards infrared precipitation with stations—a new environmental record for monitoring extremes. *Scientific Data*, 2, 150066. https://doi.org/10.1038/sdata.2015.66
3. Gao, B.-C. (1996). NDWI—A normalized difference water index for remote sensing of vegetation liquid water from space. *Remote Sensing of Environment*, 58(3), 257–266. https://doi.org/10.1016/S0034-4257(96)00067-3
4. FAO (2015). Global Administrative Unit Layers (GAUL) 2015. Food and Agriculture Organization of the United Nations.
5. Gorelick, N., et al. (2017). Google Earth Engine: Planetary-scale geospatial analysis for everyone. *Remote Sensing of Environment*, 202, 18–27. https://doi.org/10.1016/j.rse.2017.06.031
6. Runfola, D., et al. (2020). geoBoundaries: A global database of political administrative boundaries. *PLOS ONE*, 15(4), e0231866. https://doi.org/10.1371/journal.pone.0231866
7. Rouse, J. W., Haas, R. H., Schell, J. A., & Deering, D. W. (1974). Monitoring vegetation systems in the Great Plains with ERTS. *Third ERTS Symposium*, NASA SP-351, 309–317.
8. Lavery, C. (2026). diagram-design: editorial diagrams as HTML and SVG. https://github.com/cathrynlavery/diagram-design
9. Sadeghi, M., Babaeian, E., Tuller, M., & Jones, S. B. (2017). The optical trapezoid model: A novel approach to remote sensing of soil moisture applied to Sentinel-2 and Landsat-8 observations. *Remote Sensing of Environment*, 198, 52–68. https://doi.org/10.1016/j.rse.2017.05.041
10. Torres, R., et al. (2012). GMES Sentinel-1 mission. *Remote Sensing of Environment*, 120, 9–24. https://doi.org/10.1016/j.rse.2011.05.028
11. Zanaga, D., et al. (2022). ESA WorldCover 10 m 2021 v200. Zenodo. https://doi.org/10.5281/zenodo.7254221
12. Reserve Bank of India (2025). *Handbook of Statistics on Indian States 2024–25*, Tables 54–58: state-wise pattern of land use (source: Land Use Statistics at a Glance, Ministry of Agriculture and Farmers Welfare). https://www.rbi.org.in
