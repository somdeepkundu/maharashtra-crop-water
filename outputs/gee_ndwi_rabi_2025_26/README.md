# NDWI anomaly, Rabi 2025–26 (Google Earth Engine)

Made with `gee/01_compute_ndwi_anomaly_asset.js` then `gee/02_view_stats_export.js`.

| File | What it is |
|---|---|
| `MH_NDWI_anomaly_Rabi_2025_26_500m.tif` | 2 bands, EPSG:4326, ~500 m: `z` (NDWI z-score vs Rabi 2019–24), `crop` (1 = ESA WorldCover cropland) |
| `district_mean_z.csv` | Mean z on cropland per district (FAO GAUL 2015, 35 districts) |
| `class_shares.csv` | Share of analysed cropland in each anomaly class |

Map: `maps/MH_NDWI_anomaly_Rabi_2025_26.png` (drawn by `scripts/11_ndwi_anomaly_figure.py`).
Preliminary and unvalidated.
