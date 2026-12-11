"""NDWI anomaly map of Maharashtra's cropland: one season of 2025-26 against the 2019-24 baseline.

Cloud-native: reads Sentinel-2 L2A COGs straight from Earth Search (only the overview level needed),
builds a lazy Dask graph for every year, and computes once at the end.

    python scripts/10_ndwi_anomaly_map.py                       # Rabi (Nov-Feb), 200 m
    python scripts/10_ndwi_anomaly_map.py --season summer --res 100

Outputs (in --out):
    ndwi_anomaly_<season>_2025_26.tif          z-score raster (COG)
    ndwi_anomaly_<season>_2025_26.png          print-ready map
    ndwi_anomaly_<season>_2025_26_districts.csv district summary

Somdeep Kundu, RuDRA Lab, C-TARA, IIT Bombay
"""
import argparse
import time
from pathlib import Path

from dask.distributed import Client
from matplotlib.colors import BoundaryNorm, ListedColormap
from matplotlib.patches import Patch
from odc.stac import configure_s3_access, load
import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import planetary_computer as pc
import pystac_client
import rioxarray  # noqa: F401
import xarray as xr
import xvec  # noqa: F401  registers the .xvec accessor

MH_BBOX = [72.6, 15.6, 80.9, 22.1]
CRS = 'EPSG:32643'
BOUNDARY_URL = ('https://media.githubusercontent.com/media/wmgeolab/geoBoundaries/main/'
                'releaseData/gbOpen/IND/{lvl}/geoBoundaries-IND-{lvl}_simplified.geojson')

# Season -> (first month, last month); a season that crosses New Year ends in the next year
SEASONS = {
    'kharif': ((6, 1), (10, 31), 0),
    'rabi': ((11, 1), (2, 28), 1),
    'summer': ((3, 1), (5, 31), 1),
}
BASELINE_YEARS = range(2019, 2025)   # water years 2019-20 ... 2024-25
TARGET_YEAR = 2025                   # water year 2025-26

# Anomaly classes (z-score) and colours: dry = brown, normal = pale, wet = blue
Z_BINS = [-np.inf, -1.5, -0.5, 0.5, 1.5, np.inf]
Z_LABELS = ['Much drier (z < -1.5)', 'Drier (-1.5 to -0.5)', 'Near normal (±0.5)',
            'Wetter (0.5 to 1.5)', 'Much wetter (z > 1.5)']
Z_COLOURS = ['#a6611a', '#dfc27d', '#f5f5f0', '#80cdc1', '#018571']

# Cropland threshold: share of WorldCover 10 m cropland pixels inside each output pixel
CROP_FRACTION_MIN = 0.5
# Pixels need at least this many clear scenes in the season, every year, to be trusted
MIN_CLEAR_OBS = 3


def season_window(water_year, season):
    (m0, d0), (m1, d1), wrap = SEASONS[season]
    y0 = water_year if m0 >= 6 else water_year + 1
    y1 = y0 + wrap if season == 'rabi' else y0
    return f'{y0}-{m0:02d}-{d0:02d}/{y1}-{m1:02d}-{d1:02d}'


def seasonal_ndwi(catalog, period, res):
    """Lazy seasonal median NDWI and clear-scene count for one season."""
    items = catalog.search(
        collections=['sentinel-2-c1-l2a'], bbox=MH_BBOX, datetime=period,
        query={'eo:cloud_cover': {'lt': 60}},
    ).item_collection()
    print(f'  {period}: {len(items)} scenes')
    ds = load(items, bands=['nir', 'swir16', 'scl'], resolution=res, crs=CRS, bbox=MH_BBOX,
              chunks={'x': 1024, 'y': 1024}, groupby='solar_day', resampling='average')
    ds = ds.where(ds != 0)
    clear = ~ds.scl.isin([0, 1, 3, 8, 9, 10, 11])          # drop nodata, defects, cloud, shadow, cirrus, snow
    nir = (ds.nir * 0.0001 - 0.1).where(clear)
    swir = (ds.swir16 * 0.0001 - 0.1).where(clear)
    ndwi = (nir - swir) / (nir + swir)
    return ndwi.median('time'), ndwi.notnull().sum('time')


def cropland_fraction(like, res):
    """Share of ESA WorldCover cropland (class 40) in each output pixel."""
    cat = pystac_client.Client.open('https://planetarycomputer.microsoft.com/api/stac/v1',
                                    modifier=pc.sign_inplace)
    items = cat.search(collections=['esa-worldcover'], bbox=MH_BBOX,
                       datetime='2021').item_collection()
    wc = load(items, bands=['map'], resolution=10 if res < 50 else 20, crs=CRS, bbox=MH_BBOX,
              chunks={'x': 2048, 'y': 2048}, resampling='nearest').map.isel(time=0)
    factor = int(round(res / float(abs(wc.x[1] - wc.x[0]))))
    frac = (wc == 40).astype('float32').coarsen(x=factor, y=factor, boundary='trim').mean()
    return frac.interp_like(like, method='nearest')


def make_map(z_class, crop, districts, state, season, out_png, stats):
    cmap = ListedColormap(Z_COLOURS)
    norm = BoundaryNorm(np.arange(-0.5, 5.5, 1), cmap.N)
    fig = plt.figure(figsize=(13.5, 8.6), dpi=200)
    ax = fig.add_axes([0.045, 0.085, 0.70, 0.815])
    ax.set_facecolor('#eef3f6')
    noncrop = xr.where(crop.notnull() & (crop < CROP_FRACTION_MIN), 1.0, np.nan)
    noncrop.plot.imshow(ax=ax, cmap=ListedColormap(['#e4e1da']), add_colorbar=False)
    z_class.plot.imshow(ax=ax, cmap=cmap, norm=norm, add_colorbar=False, interpolation='nearest')
    districts.boundary.plot(ax=ax, color='#6b6559', lw=0.35)
    state.boundary.plot(ax=ax, color='#1f2a30', lw=1.3)
    xmin, ymin, xmax, ymax = state.total_bounds
    ax.set_xlim(xmin - 15000, xmax + 15000)
    ax.set_ylim(ymin - 15000, ymax + 15000)
    ax.set_aspect('equal')
    ax.set_xticks([]); ax.set_yticks([]); ax.set_xlabel(''); ax.set_ylabel(''); ax.set_title('')
    for s in ax.spines.values():
        s.set_color('#999'); s.set_lw(.6)
    # scale bar (UTM metres) and north arrow
    x0, y0 = xmax - 180000, ymin + 10000
    ax.plot([x0, x0 + 100000], [y0, y0], color='#1f2a30', lw=3, solid_capstyle='butt')
    ax.plot([x0, x0 + 50000], [y0, y0], color='white', lw=1.6, solid_capstyle='butt')
    ax.text(x0, y0 + 9000, '0', fontsize=7.5, ha='center')
    ax.text(x0 + 100000, y0 + 9000, '100 km', fontsize=7.5, ha='center')
    ax.annotate('N', xy=(xmax, ymax), xytext=(xmax, ymax - 45000), ha='center', fontsize=11,
                fontweight='bold', arrowprops=dict(arrowstyle='-|>', color='#1f2a30', lw=1.4))
    handles = [Patch(fc=c, ec='#999', lw=.4, label=l) for c, l in zip(Z_COLOURS, Z_LABELS)]
    handles.append(Patch(fc='#e4e1da', ec='#999', lw=.4, label='Not cropland'))
    handles.append(Patch(fc='white', ec='#999', lw=.4, label='Too cloudy / no data'))
    leg = ax.legend(handles=handles, loc='upper left', bbox_to_anchor=(1.03, 0.98), fontsize=8.5,
                    frameon=False, title='NDWI anomaly, z-score\nvs 2019–24', title_fontsize=9.5)
    leg._legend_box.align = 'left'
    lines = [f"Cropland analysed: {stats['crop_km2']:,.0f} km²",
             f"Drier than normal: {stats['dry_pct']:.0f}%",
             f"Near normal: {stats['norm_pct']:.0f}%",
             f"Wetter than normal: {stats['wet_pct']:.0f}%"]
    fig.text(0.79, 0.40, '\n'.join(lines), fontsize=9, color='#1f2a30', va='top', linespacing=1.7)
    window = season_window(TARGET_YEAR, season).replace('/', ' to ')
    fig.text(0.045, 0.955, f'Crop water anomaly, {season.capitalize()} 2025–26: NDWI against 2019–24',
             fontsize=14, fontweight='bold', color='#1f2a30')
    fig.text(0.045, 0.925, f'Seasonal median NDWI ({window}) on cropland, as a z-score against the same '
             f'season in water years 2019–20 to 2024–25. Sentinel-2 L2A.', fontsize=9, color='#4a5560')
    fig.text(0.045, 0.022, 'Cropland: ESA WorldCover 2021, ≥ 50% of pixel. Boundaries: geoBoundaries '
             '(CC BY 4.0), display only. Projection: UTM 43N (EPSG:32643).', fontsize=7.5, color='#777')
    fig.text(0.975, 0.022, 'Somdeep Kundu, RuDRA Lab, C-TARA, IIT Bombay', fontsize=7.5,
             color='#777', ha='right')
    fig.savefig(out_png, dpi=200)
    plt.close(fig)


def process(season, res, out):
    out.mkdir(parents=True, exist_ok=True)
    configure_s3_access(aws_unsigned=True)
    catalog = pystac_client.Client.open('https://earth-search.aws.element84.com/v1')

    # 1. Lazy seasonal NDWI for every year (nothing computed yet)
    print('Building the graph')
    meds, counts = [], []
    for wy in [*BASELINE_YEARS, TARGET_YEAR]:
        m, n = seasonal_ndwi(catalog, season_window(wy, season), res)
        meds.append(m.assign_coords(water_year=wy))
        counts.append(n.assign_coords(water_year=wy))
    ndwi = xr.concat(meds, 'water_year', join='override')
    nobs = xr.concat(counts, 'water_year', join='override')

    # 2. Baseline statistics and z-score, still lazy
    base = ndwi.sel(water_year=list(BASELINE_YEARS))
    mean, std = base.mean('water_year'), base.std('water_year')
    z = (ndwi.sel(water_year=TARGET_YEAR) - mean) / std.where(std > 0.01)
    trusted = (nobs >= MIN_CLEAR_OBS).all('water_year')
    z = z.where(trusted)

    # 3. Cropland threshold
    crop = cropland_fraction(z, res)
    z_crop = z.where(crop >= CROP_FRACTION_MIN)

    # 4. Compute once
    print('Computing')
    t0 = time.time()
    z_crop, crop = xr.align(*[a.compute() for a in (z_crop, crop)], join='override')
    print(f'  done in {(time.time() - t0) / 60:.1f} min')

    # 5. Clip to the state and classify
    state = gpd.read_file(BOUNDARY_URL.format(lvl='ADM1'))
    state = state[state.shapeName == 'Mahārāshtra'].to_crs(CRS)
    districts = gpd.read_file(BOUNDARY_URL.format(lvl='ADM2')).to_crs(CRS)
    districts = districts[districts.representative_point().within(state.union_all().buffer(1000))]
    z_crop = z_crop.rio.write_crs(CRS).rio.clip(state.geometry, drop=False)
    crop = crop.rio.write_crs(CRS).rio.clip(state.geometry, drop=False)
    z_class = xr.apply_ufunc(np.digitize, z_crop, kwargs={'bins': Z_BINS[1:-1]}).where(z_crop.notnull())

    # 6. Save raster and district table
    tag = f'ndwi_anomaly_{season}_2025_26'
    z_crop.astype('float32').rio.to_raster(out / f'{tag}.tif', driver='COG')
    px_km2 = (res / 1000) ** 2
    valid = z_crop.notnull()
    stats = {'crop_km2': float(valid.sum()) * px_km2,
             'dry_pct': float((z_crop < -0.5).sum() / valid.sum() * 100),
             'norm_pct': float((abs(z_crop) <= 0.5).sum() / valid.sum() * 100),
             'wet_pct': float((z_crop > 0.5).sum() / valid.sum() * 100)}
    zs = z_crop.xvec.zonal_stats(districts.geometry, x_coords='x', y_coords='y',
                                 stats=['mean'], method='exactextract')
    tab = pd.DataFrame({'district': districts.shapeName.values,
                        'mean_z': np.round(zs.values.ravel(), 2)}).sort_values('mean_z')
    tab.to_csv(out / f'{tag}_districts.csv', index=False)
    print(stats)

    # 7. Map
    make_map(z_class, crop, districts, state, season, out / f'{tag}.png', stats)
    print('Saved', out / f'{tag}.png')


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--season', choices=SEASONS, default='rabi')
    p.add_argument('--res', type=int, default=200, help='output resolution in metres')
    p.add_argument('--out', default='outputs/anomaly')
    a = p.parse_args()
    client = Client()
    print('Dask dashboard:', client.dashboard_link)
    try:
        process(a.season, a.res, Path(a.out).expanduser())
    finally:
        client.retire_workers()
        time.sleep(1)
        client.shutdown()


if __name__ == '__main__':
    main()
