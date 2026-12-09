"""Download CHIRPS v2.0 daily rainfall for Maharashtra and save daily + monthly totals.

    python scripts/02_download_chirps.py --start 2019-06-01 --end 2026-05-31

Reads the global daily COGs over HTTP, clipped to Maharashtra, so only a small window is read.
Recent months may only exist as 'prelim' files; the script falls back to those.
Output: data/raw/chirps/chirps_daily_mh.nc and chirps_monthly_mh.nc

Somdeep Kundu, RuDRA Lab, C-TARA, IIT Bombay
"""
import argparse
from pathlib import Path

import pandas as pd
import rioxarray as rxr
import xarray as xr

MH_BBOX = [72.6, 15.6, 80.9, 22.1]
FINAL = 'https://data.chc.ucsb.edu/products/CHIRPS-2.0/global_daily/cogs/p05/{y}/chirps-v2.0.{d}.cog'
PRELIM = 'https://data.chc.ucsb.edu/products/CHIRPS-2.0/prelim/global_daily/tifs/p05/{y}/chirps-v2.0.{d}.tif'


def read_day(day):
    d = day.strftime('%Y.%m.%d')
    for url in (FINAL, PRELIM):
        try:
            da = rxr.open_rasterio(url.format(y=day.year, d=d)).squeeze('band', drop=True)
            da = da.rio.clip_box(*MH_BBOX).load()
            return da.where(da >= 0).expand_dims(time=[day])
        except Exception:
            continue
    print('  missing', d)
    return None


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--start', default='2019-06-01')
    p.add_argument('--end', default='2026-05-31')
    p.add_argument('--out', default='data/raw/chirps')
    a = p.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    days = []
    for day in pd.date_range(a.start, a.end, freq='D'):
        if day.day == 1:
            print(day.strftime('%Y-%m'))
        da = read_day(day)
        if da is not None:
            days.append(da)
    daily = xr.concat(days, 'time').rename('precip')
    daily.attrs['units'] = 'mm/day'
    daily.to_netcdf(out / 'chirps_daily_mh.nc', encoding={'precip': {'zlib': True}})
    daily.resample(time='1MS').sum(min_count=1).to_netcdf(out / 'chirps_monthly_mh.nc')
    print('saved', len(days), 'days')


if __name__ == '__main__':
    main()
