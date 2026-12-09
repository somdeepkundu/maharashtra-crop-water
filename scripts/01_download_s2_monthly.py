"""Download monthly Sentinel-2 composites (NDVI, NDWI, STR) for Maharashtra, tile by tile.

Runs on the lab server. Resumable: tiles already on disk are skipped.

    python scripts/01_download_s2_monthly.py --start 2025-06-01 --end 2026-05-31
    python scripts/01_download_s2_monthly.py --test          # one tile only (Sinnar)

Output: data/raw/s2_monthly/<period>/tile_<row>_<col>.nc  (int16, x10000, compressed)

Somdeep Kundu, RuDRA Lab, C-TARA, IIT Bombay
"""
import argparse
import time
from pathlib import Path

from dask.distributed import Client
from odc.stac import configure_s3_access, load
import numpy as np
import pystac_client
import rioxarray  # noqa: F401

MH_BBOX = [72.6, 15.6, 80.9, 22.1]   # Maharashtra, lon/lat
TILE_DEG = 0.5
RES = 20
STAC = 'https://earth-search.aws.element84.com/v1'


def tiles(bbox, step):
    lons = np.arange(bbox[0], bbox[2], step)
    lats = np.arange(bbox[1], bbox[3], step)
    for r, lat in enumerate(lats):
        for c, lon in enumerate(lons):
            yield r, c, [round(lon, 3), round(lat, 3), round(lon + step, 3), round(lat + step, 3)]


def keep_tile(tile_bbox, boundary):
    if boundary is None:
        return True
    from shapely.geometry import box
    return boundary.intersects(box(*tile_bbox))


def process_tile(catalog, tile_bbox, period, out_path):
    items = catalog.search(
        collections=['sentinel-2-c1-l2a'], bbox=tile_bbox, datetime=period,
        query={'eo:cloud_cover': {'lt': 70}},
    ).item_collection()
    if len(items) == 0:
        print('  no scenes')
        return
    ds = load(items, bands=['red', 'nir', 'swir16', 'swir22', 'scl'], resolution=RES,
              crs='EPSG:32643', bbox=tile_bbox, chunks={'x': 1024, 'y': 1024},
              groupby='solar_day')
    ds = ds.where(ds != 0)
    bands = ['red', 'nir', 'swir16', 'swir22']
    s2 = (ds[bands] * 0.0001 - 0.1).where(~ds.scl.isin([3, 8, 9, 10]))
    out = s2[[]]
    out['ndvi'] = (s2.nir - s2.red) / (s2.nir + s2.red)
    out['ndwi'] = (s2.nir - s2.swir16) / (s2.nir + s2.swir16)
    sw2 = s2.swir22.clip(min=0.01)
    out['str'] = (1 - sw2) ** 2 / (2 * sw2) / 100   # /100 so it fits int16 x10000
    out['n_obs'] = s2.nir.notnull().astype('float32')
    monthly = out[['ndvi', 'ndwi', 'str']].resample(time='1MS').median()
    monthly['n_obs'] = out.n_obs.resample(time='1MS').sum()
    monthly = monthly.compute()
    enc = {v: {'dtype': 'int16', 'scale_factor': 1e-4, '_FillValue': -32768, 'zlib': True,
               'complevel': 4} for v in ['ndvi', 'ndwi', 'str']}
    enc['n_obs'] = {'dtype': 'int16', '_FillValue': -1, 'zlib': True}
    tmp = out_path.with_suffix('.part')
    monthly.to_netcdf(tmp, encoding=enc)
    tmp.rename(out_path)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--start', default='2025-06-01')
    p.add_argument('--end', default='2026-05-31')
    p.add_argument('--out', default='data/raw/s2_monthly')
    p.add_argument('--boundary', default=None, help='Maharashtra boundary file to skip outside tiles')
    p.add_argument('--test', action='store_true', help='run only the Sinnar tile')
    a = p.parse_args()

    period = f'{a.start}/{a.end}'
    out_dir = Path(a.out) / f'{a.start[:7]}_{a.end[:7]}'
    out_dir.mkdir(parents=True, exist_ok=True)
    boundary = None
    if a.boundary:
        import geopandas as gpd
        boundary = gpd.read_file(a.boundary).to_crs(4326).union_all()

    configure_s3_access(aws_unsigned=True)
    catalog = pystac_client.Client.open(STAC)
    client = Client()
    print('Dask dashboard:', client.dashboard_link)
    try:
        todo = [(r, c, b) for r, c, b in tiles(MH_BBOX, TILE_DEG) if keep_tile(b, boundary)]
        if a.test:
            todo = [(0, 0, [73.80, 19.65, 74.30, 20.15])]
        for i, (r, c, b) in enumerate(todo, 1):
            out_path = out_dir / f'tile_{r:02d}_{c:02d}.nc'
            if out_path.exists():
                continue
            t0 = time.time()
            print(f'[{i}/{len(todo)}] tile {r},{c} {b}')
            try:
                process_tile(catalog, b, period, out_path)
                print(f'  done in {(time.time() - t0) / 60:.1f} min')
            except Exception as e:   # log and move on; rerun the script to retry
                print(f'  FAILED: {e}')
    finally:
        client.close()


if __name__ == '__main__':
    main()
