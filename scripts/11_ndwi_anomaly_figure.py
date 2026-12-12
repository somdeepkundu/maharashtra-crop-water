import rioxarray as rx, numpy as np, pandas as pd, geopandas as gpd, matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.colors import ListedColormap, BoundaryNorm
from matplotlib.patches import Patch
plt.rcParams['font.family']='DejaVu Sans'
G='/home/claude/mapwork/'
S=gpd.read_file(G+'geoBoundaries-IND-ADM1_simplified.geojson'); D=gpd.read_file(G+'geoBoundaries-IND-ADM2_simplified.geojson')
mh=S[S.shapeName=='Mahārāshtra']; Dm=D[D.representative_point().within(mh.union_all().buffer(.01))]
a=rx.open_rasterio('z.tif',masked=True); a=a.rio.clip(mh.geometry,drop=False)
z=a.sel(band=1); crop=a.sel(band=2)
cl=xr=None
zc=z.where(crop==1)
cls=np.full(zc.shape,np.nan); v=zc.values
cls[v<-1.5]=0; cls[(v>=-1.5)&(v<-.5)]=1; cls[(v>=-.5)&(v<=.5)]=2; cls[(v>.5)&(v<=1.5)]=3; cls[v>1.5]=4
noncrop=np.where((crop.values==0)&~np.isnan(crop.values),1,np.nan)
nodata=np.where((crop.values==1)&np.isnan(v),1,np.nan)
# area weights
lat=z.y.values; w=np.cos(np.radians(lat))[:,None]*np.ones(v.shape)
px=(0.004491576420597608*111.32)**2
ar=lambda m: float((w*m).sum()*px)
tot=ar(~np.isnan(cls)); sh=[ar(cls==k)/tot*100 for k in range(5)]
cropkm=ar(crop.values==1); nd=ar(~np.isnan(nodata))/cropkm*100
print(f'cropland analysed {tot:.0f} km2; cropland total {cropkm:.0f}; no-data share {nd:.1f}%'); print('shares',[round(s,1) for s in sh])
pd.DataFrame({'class':['much drier','drier','near normal','wetter','much wetter'],'pct':np.round(sh,1)}).to_csv('class_shares.csv',index=False)
ext=[float(z.x.min()),float(z.x.max()),float(z.y.min()),float(z.y.max())]
cols=['#a6611a','#dfc27d','#f5f5f0','#80cdc1','#018571']
fig=plt.figure(figsize=(13.5,8.6),dpi=200); ax=fig.add_axes([0.045,0.085,0.70,0.815]); ax.set_facecolor('#eef3f6')
S.plot(ax=ax,color='#f4f2ec',edgecolor='#c9c4b8',lw=.6); mh.plot(ax=ax,color='white',edgecolor='none')
ax.imshow(noncrop,extent=ext,cmap=ListedColormap(['#e4e1da']),interpolation='nearest',zorder=2)
ax.imshow(nodata,extent=ext,cmap=ListedColormap(['#ffffff']),interpolation='nearest',zorder=2)
ax.imshow(cls,extent=ext,cmap=ListedColormap(cols),norm=BoundaryNorm(np.arange(-.5,5.5,1),5),interpolation='nearest',zorder=3)
Dm.boundary.plot(ax=ax,color='#6b6559',lw=.4,zorder=4); mh.boundary.plot(ax=ax,color='#1f2a30',lw=1.4,zorder=5)
for nm,x,y in [('Mumbai',72.88,19.08),('Pune',73.86,18.52),('Nagpur',79.09,21.15),('Aurangabad',75.34,19.88),('Nashik',73.79,20.0),('Kolhapur',74.24,16.70),('Amravati',77.75,20.93),('Solapur',75.91,17.66)]:
    ax.plot(x,y,marker='s',ms=3.5,color='#1f2a30',zorder=6)
    ax.text(x+.07,y+.07,nm,fontsize=7.5,color='#1f2a30',style='italic',zorder=6,path_effects=[pe.withStroke(linewidth=2.5,foreground='white')])
ax.text(72.62,17.3,'Arabian Sea',fontsize=10,color='#6f8b99',style='italic',rotation=90)
ax.set_xlim(72.4,81.1); ax.set_ylim(15.5,22.2); ax.set_aspect(1/np.cos(np.radians(19)))
ax.set_xticks(range(73,81)); ax.set_yticks(range(16,23))
ax.set_xticklabels([f'{i}°E' for i in range(73,81)],fontsize=8,color='#555'); ax.set_yticklabels([f'{i}°N' for i in range(16,23)],fontsize=8,color='#555')
for s in ax.spines.values(): s.set_color('#999'); s.set_lw(.6)
km=100/(111.32*np.cos(np.radians(16))); x0,y0=79.0,15.8
ax.plot([x0,x0+km],[y0,y0],color='#1f2a30',lw=3,solid_capstyle='butt'); ax.plot([x0,x0+km/2],[y0,y0],color='white',lw=1.6,solid_capstyle='butt')
ax.text(x0,y0+.08,'0',fontsize=7.5,ha='center'); ax.text(x0+km,y0+.08,'100 km',fontsize=7.5,ha='center')
ax.annotate('N',xy=(80.8,17.4),xytext=(80.8,16.95),ha='center',fontsize=11,fontweight='bold',arrowprops=dict(arrowstyle='-|>',color='#1f2a30',lw=1.4))
labs=['Much drier (z < −1.5)','Drier (−1.5 to −0.5)','Near normal (±0.5)','Wetter (0.5 to 1.5)','Much wetter (z > 1.5)']
h=[Patch(fc=c,ec='#999',lw=.4,label=f'{l}  ·  {s:.0f}%') for c,l,s in zip(cols,labs,sh)]
h+= [Patch(fc='#e4e1da',ec='#999',lw=.4,label='Not cropland')]
lg=ax.legend(handles=h,loc='upper left',bbox_to_anchor=(1.03,1.0),fontsize=8.5,frameon=False,title='NDWI anomaly (z-score)\nshare of cropland analysed',title_fontsize=9.5); lg._legend_box.align='left'
d=pd.read_csv('d.csv').sort_values('mean_z')
hi=d.tail(3)[::-1]; lo=d.head(3)
txt=['Wettest districts (mean z)']+[f'  {r.ADM2_NAME}  {r.mean_z:+.2f}' for r in hi.itertuples()]+['','Lowest districts (mean z)']+[f'  {r.ADM2_NAME}  {r.mean_z:+.2f}' for r in lo.itertuples()]
fig.text(0.775,0.62,'\n'.join(txt),fontsize=8.8,color='#1f2a30',va='top',linespacing=1.6)
fig.text(0.045,0.955,'Rabi 2025–26 crop water was above normal across most of Maharashtra',fontsize=14,fontweight='bold',color='#1f2a30')
fig.text(0.045,0.925,'Seasonal median NDWI on cropland (Nov 2025 – Feb 2026) as a z-score against Rabi 2019–20 to 2024–25. Sentinel-2 L2A, SCL cloud mask, 500 m.',fontsize=9,color='#4a5560')
fig.text(0.045,0.022,'Cropland: ESA WorldCover 2021 (class 40). Pixels need ≥ 3 clear scenes in every season. Boundaries: geoBoundaries (CC BY 4.0), display only. WGS 84.',fontsize=7.5,color='#777')
fig.text(0.975,0.022,'Somdeep Kundu, RuDRA Lab, C-TARA, IIT Bombay',fontsize=7.5,color='#777',ha='right')
ax.set_xlabel('');ax.set_ylabel('')
fig.savefig('MH_NDWI_anomaly_Rabi_2025_26.png',dpi=200)
