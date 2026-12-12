"""Turn the Earth Engine irrigated-area exports into the statewide map, totals and report section.

    python scripts/12_irrigated_area_outputs.py --tif MH_irrigated_class_2025_26_100m.tif \
        --csv MH_irrigated_area_districts_2025_26.csv

Inputs (from gee/03_irrigated_area.js):
    --tif  class raster: 0 not cropland, 1 rainfed, 2 irrigated Rabi, 3 irrigated Rabi + Summer
    --csv  hectares per district at 30 m (summed here to state totals; preferred for numbers)
Outputs:
    maps/MH_irrigated_rainfed_2025_26.png
    outputs/irrigated_area_2025_26/state_totals.csv
    report/latex/generated/irrigated_section.tex   (\\input by report.tex)
    report/latex/generated/irrigated_section.md    (merged into the Word version)

RuDRA Lab, C-TARA, IIT Bombay
"""
import argparse
from pathlib import Path

from matplotlib.colors import BoundaryNorm, ListedColormap
from matplotlib.patches import Patch
import geopandas as gpd
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import rioxarray as rxr

ROOT = Path(__file__).resolve().parents[1]
CLASSES = ['Not cropland', 'Rainfed cropland', 'Irrigated, late Rabi', 'Irrigated, Summer or perennial']
COLOURS = ['#e4e1da', '#d9b26a', '#5aa9d6', '#1d5f9e']


def area_from_raster(cls):
    """Hectares per class from a lat/lon raster (pixel area shrinks with latitude)."""
    res_x, res_y = (abs(r) for r in cls.rio.resolution())
    lat = cls.y.values
    px_ha = (res_x * 111320) * (res_y * 110574) * np.cos(np.radians(lat))[:, None] / 1e4
    v = cls.values
    return {k: float((px_ha * (v == k)).sum()) for k in range(4)}


def totals(tif_areas, csv_path):
    if csv_path:
        d = pd.read_csv(csv_path)
        t = {'total_ha': d.total_ha.sum(), 'cropland_ha': d.cropland_ha.sum(),
             'rainfed_ha': d.rainfed_ha.sum(), 'irrigated_rabi_ha': d.irrigated_rabi_ha.sum(),
             'irrigated_rabi_summer_ha': d.irrigated_rabi_summer_ha.sum(),
             'irrigated_total_ha': d.irrigated_total_ha.sum(), 'source': 'GEE 30 m district sums'}
    else:
        a = tif_areas
        t = {'total_ha': sum(a.values()), 'cropland_ha': a[1] + a[2] + a[3], 'rainfed_ha': a[1],
             'irrigated_rabi_ha': a[2], 'irrigated_rabi_summer_ha': a[3],
             'irrigated_total_ha': a[2] + a[3], 'source': '100 m class raster'}
    return t


def lakh(ha):
    return f'{ha / 1e5:,.1f} lakh ha'


def make_map(cls, state, districts, t, out_png):
    fig = plt.figure(figsize=(13.5, 8.6), dpi=200)
    ax = fig.add_axes([0.045, 0.085, 0.70, 0.815])
    ax.set_facecolor('#eef3f6')
    ext = [float(cls.x.min()), float(cls.x.max()), float(cls.y.min()), float(cls.y.max())]
    img = np.where(cls.values == 255, np.nan, cls.values).astype('float32')
    ax.imshow(img, extent=ext, cmap=ListedColormap(COLOURS), norm=BoundaryNorm(np.arange(-.5, 4.5, 1), 4),
              interpolation='nearest', zorder=2)
    districts.boundary.plot(ax=ax, color='#6b6559', lw=.35, zorder=4)
    state.boundary.plot(ax=ax, color='#1f2a30', lw=1.4, zorder=5)
    for nm, x, y in [('Mumbai', 72.88, 19.08), ('Pune', 73.86, 18.52), ('Nagpur', 79.09, 21.15),
                     ('Aurangabad', 75.34, 19.88), ('Nashik', 73.79, 20.0), ('Kolhapur', 74.24, 16.70),
                     ('Amravati', 77.75, 20.93), ('Solapur', 75.91, 17.66)]:
        ax.plot(x, y, marker='s', ms=3.5, color='#1f2a30', zorder=6)
        ax.text(x + .07, y + .07, nm, fontsize=7.5, color='#1f2a30', style='italic', zorder=6,
                path_effects=[pe.withStroke(linewidth=2.5, foreground='white')])
    ax.set_xlim(72.4, 81.1); ax.set_ylim(15.5, 22.2); ax.set_aspect(1 / np.cos(np.radians(19)))
    ax.set_xticks(range(73, 81)); ax.set_yticks(range(16, 23))
    ax.set_xticklabels([f'{i}°E' for i in range(73, 81)], fontsize=8, color='#555')
    ax.set_yticklabels([f'{i}°N' for i in range(16, 23)], fontsize=8, color='#555')
    ax.set_xlabel(''); ax.set_ylabel('')
    for s in ax.spines.values():
        s.set_color('#999'); s.set_lw(.6)
    km = 100 / (111.32 * np.cos(np.radians(16))); x0, y0 = 79.0, 15.8
    ax.plot([x0, x0 + km], [y0, y0], color='#1f2a30', lw=3, solid_capstyle='butt')
    ax.plot([x0, x0 + km / 2], [y0, y0], color='white', lw=1.6, solid_capstyle='butt')
    ax.text(x0, y0 + .08, '0', fontsize=7.5, ha='center'); ax.text(x0 + km, y0 + .08, '100 km', fontsize=7.5, ha='center')
    ax.annotate('N', xy=(80.8, 17.4), xytext=(80.8, 16.95), ha='center', fontsize=11, fontweight='bold',
                arrowprops=dict(arrowstyle='-|>', color='#1f2a30', lw=1.4))
    crop = t['cropland_ha']
    shares = [None, t['rainfed_ha'] / crop, t['irrigated_rabi_ha'] / crop, t['irrigated_rabi_summer_ha'] / crop]
    h = [Patch(fc=COLOURS[0], ec='#999', lw=.4, label=CLASSES[0])]
    h += [Patch(fc=COLOURS[k], ec='#999', lw=.4, label=f'{CLASSES[k]}  ·  {shares[k]*100:.0f}%') for k in (1, 2, 3)]
    lg = ax.legend(handles=h, loc='upper left', bbox_to_anchor=(1.03, 1.0), fontsize=8.5, frameon=False,
                   title='Class  ·  share of cropland', title_fontsize=9.5)
    lg._legend_box.align = 'left'
    lines = ['Maharashtra, 2025–26',
             f"Geographical area   {lakh(t['total_ha'])}",
             f"Cropland            {lakh(t['cropland_ha'])}",
             f"Irrigated           {lakh(t['irrigated_total_ha'])}  ({t['irrigated_total_ha']/crop*100:.0f}%)",
             f"Rainfed             {lakh(t['rainfed_ha'])}  ({t['rainfed_ha']/crop*100:.0f}%)"]
    fig.text(0.765, 0.66, '\n'.join(lines), fontsize=8.3, color='#1f2a30', va='top', linespacing=1.7,
             family='DejaVu Sans Mono')
    fig.text(0.045, 0.955, f"{t['irrigated_total_ha']/crop*100:.0f}% of Maharashtra's cropland was irrigated in 2025–26",
             fontsize=14, fontweight='bold', color='#1f2a30')
    fig.text(0.045, 0.925, 'Irrigated = cropland still green (Sentinel-2 NDVI ≥ 0.5) in late Rabi (15 Feb – 31 Mar) or Summer '
             '(Apr–May) while CHIRPS rainfall stayed below 30 mm.', fontsize=9, color='#4a5560')
    fig.text(0.045, 0.022, 'Cropland: ESA WorldCover 2021. Map at 100 m; areas from Google Earth Engine. Boundaries: '
             'geoBoundaries (CC BY 4.0), display only. WGS 84.', fontsize=7.5, color='#777')
    fig.text(0.975, 0.022, 'RuDRA Lab, C-TARA, IIT Bombay', fontsize=7.5, color='#777', ha='right')
    fig.savefig(out_png, dpi=200)
    plt.close(fig)


def write_sections(t, gen):
    crop = t['cropland_ha']
    p = lambda k: t[k] / crop * 100
    rows = [('Geographical area of the state', t['total_ha'], None),
            ('Cropland', crop, 100.0),
            ('Irrigated cropland', t['irrigated_total_ha'], p('irrigated_total_ha')),
            ('\u2003Late Rabi only', t['irrigated_rabi_ha'], p('irrigated_rabi_ha')),
            ('\u2003Summer or perennial', t['irrigated_rabi_summer_ha'], p('irrigated_rabi_summer_ha')),
            ('Rainfed cropland', t['rainfed_ha'], p('rainfed_ha'))]
    head = (f"In water year 2025--26, Maharashtra had about {lakh(crop)} of cropland, of which "
            f"{lakh(t['irrigated_total_ha'])} ({p('irrigated_total_ha'):.0f}\\%) was irrigated and "
            f"{lakh(t['rainfed_ha'])} ({p('rainfed_ha'):.0f}\\%) was rainfed (Figure~\\ref{{fig:irr}}, Table~\\ref{{tab:irr}}).")
    tex = ['\\section{Irrigated and rainfed area, 2025--26}\\label{sec:irr}', head, '',
           '\\begin{figure}[!htbp]\\centering',
           '\\includegraphics[width=\\linewidth]{figures/fig5_irrigated_rainfed.png}',
           '\\caption{Irrigated and rainfed cropland in Maharashtra, water year 2025--26.}\\label{fig:irr}',
           '\\end{figure}', '',
           '\\begin{table}[H]\\centering\\small',
           '\\caption{Statewide area, water year 2025--26.}\\label{tab:irr}',
           '\\begin{tabular}{lrrr}\\toprule',
           'Class & Hectares & Lakh ha & Share of cropland\\\\\\midrule']
    for name, ha, sh in rows:
        name = name.replace('\u2003', '\\quad ')
        tex.append(f"{name} & {ha:,.0f} & {ha/1e5:,.1f} & {'--' if sh is None else f'{sh:.1f}\\%'}\\\\")
    tex += ['\\bottomrule\\end{tabular}\\end{table}', '',
            'Irrigated cropland is cropland that stayed green (Sentinel-2 90th-percentile NDVI $\\ge 0.5$) in late Rabi '
            '(15 February -- 31 March) or Summer (April--May) while CHIRPS rainfall in that window stayed below 30~mm. '
            'By then long-duration Kharif crops (cotton, tur) are harvested and Rabi crops grown on residual soil moisture '
            'have matured, so a crop that is still green is being watered. Land green in Summer includes perennial crops '
            'such as sugarcane and orchards. A first run that tested December--February instead counted 81\\% of cropland '
            'as irrigated, because cotton, tur and moisture-fed Rabi crops are still green then; it was discarded. '
            f"The mapped cropland ({lakh(crop)}) is close to the official net sown area of about 173--174 lakh ha "
            f"\\cite{{rbi2024}}. The irrigated area ({lakh(t['irrigated_total_ha'])}) is higher than the official net irrigated "
            'area of about 31 lakh ha \\cite{rbi2024}. Official figures count area by source of irrigation and are known to '
            'under-record private wells, while the satellite class also includes irrigated orchards; the gap will be examined '
            'district by district. '
            f"Areas are computed in Google Earth Engine ({t['source']}). The thresholds are first values, not yet "
            'calibrated on the field sites, and the numbers are preliminary.']
    (gen / 'irrigated_section.tex').write_text('\n'.join(tex) + '\n')
    md = ['# 5. Irrigated and rainfed area, 2025–26', '',
          head.replace('--', '–').replace('\\%', '%').replace('Figure~\\ref{fig:irr}', 'Figure 5')
              .replace('Table~\\ref{tab:irr}', 'Table 5'), '',
          '![Figure 5. Irrigated and rainfed cropland in Maharashtra, water year 2025–26.](figures/fig5_irrigated_rainfed.png){width=100%}',
          '', 'Table: Table 5. Statewide area, water year 2025–26.', '',
          '| Class | Hectares | Lakh ha | Share of cropland |', '|---|---:|---:|---:|']
    for name, ha, sh in rows:
        md.append(f"| {name} | {ha:,.0f} | {ha/1e5:,.1f} | {'–' if sh is None else f'{sh:.1f}%'} |")
    md += ['', 'Irrigated cropland is cropland that stayed green (Sentinel-2 90th-percentile NDVI ≥ 0.5) in late Rabi '
           '(15 February – 31 March) or Summer (April–May) while CHIRPS rainfall in that window stayed below 30 mm. '
           'By then long-duration Kharif crops (cotton, tur) are harvested and Rabi crops grown on residual soil moisture '
           'have matured, so a crop that is still green is being watered. Land green in Summer includes perennial crops '
           'such as sugarcane and orchards. A first run that tested December–February instead counted 81% of cropland '
           'as irrigated, because cotton, tur and moisture-fed Rabi crops are still green then; it was discarded. '
           f"The mapped cropland ({lakh(crop)}) is close to the official net sown area of about 173–174 lakh ha [12]. "
           f"The irrigated area ({lakh(t['irrigated_total_ha'])}) is higher than the official net irrigated area of about 31 lakh ha [12]. "
           'Official figures count area by source of irrigation and are known to under-record private wells, while the '
           'satellite class also includes irrigated orchards; the gap will be examined district by district. '
           f"Areas are computed in Google Earth Engine ({t['source']}). The thresholds are first values, not yet "
           'calibrated on the field sites, and the numbers are preliminary.', '']
    (gen / 'irrigated_section.md').write_text('\n'.join(md))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--tif', required=True)
    ap.add_argument('--csv')
    a = ap.parse_args()
    state = gpd.read_file(ROOT / 'data/boundaries/maharashtra_state.geojson')
    districts = gpd.read_file(ROOT / 'data/boundaries/maharashtra_districts.geojson')
    cls = rxr.open_rasterio(a.tif).squeeze('band', drop=True).astype('uint8')
    cls = cls.rio.write_nodata(255).rio.clip(state.geometry, drop=True)
    t = totals(None if a.csv else area_from_raster(cls.where(cls != 255)), a.csv)
    cls = cls.isel(x=slice(None, None, 2), y=slice(None, None, 2))   # 200 m display, no class bias
    out = ROOT / 'outputs/irrigated_area_2025_26'; out.mkdir(parents=True, exist_ok=True)
    pd.DataFrame([t]).to_csv(out / 'state_totals.csv', index=False)
    gen = ROOT / 'report/latex/generated'; gen.mkdir(parents=True, exist_ok=True)
    png = ROOT / 'maps/MH_irrigated_rainfed_2025_26.png'
    make_map(cls, state, districts, t, png)
    (ROOT / 'report/latex/figures/fig5_irrigated_rainfed.png').write_bytes(png.read_bytes())
    write_sections(t, gen)
    print({k: (round(v) if isinstance(v, float) else v) for k, v in t.items()})


if __name__ == '__main__':
    main()
