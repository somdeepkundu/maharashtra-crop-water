import geopandas as gpd, numpy as np, matplotlib.pyplot as plt
from shapely.geometry import box
import matplotlib.patheffects as pe
plt.rcParams['font.family']='DejaVu Sans'
S=gpd.read_file('geoBoundaries-IND-ADM1_simplified.geojson')
D=gpd.read_file('geoBoundaries-IND-ADM2_simplified.geojson')
mh=S[S.shapeName=='Mahārāshtra']; mhg=mh.union_all()
Dm=D[D.representative_point().within(mhg.buffer(0.01))]
tiles=[box(x,y,x+.5,y+.5) for y in np.arange(15.6,22.1,.5) for x in np.arange(72.6,80.9,.5)]
T=gpd.GeoDataFrame(geometry=tiles,crs=4326); T['in']=T.intersects(mhg)
print('districts',len(Dm),'tiles total',len(T),'tiles in state',int(T['in'].sum()))
fig=plt.figure(figsize=(13.5,8.6),dpi=200); ax=fig.add_axes([0.045,0.085,0.70,0.815])
ax.set_facecolor('#eef3f6')
S.plot(ax=ax,color='#f4f2ec',edgecolor='#c9c4b8',lw=.6)
mh.plot(ax=ax,color='#ffffff',edgecolor='none')
Dm.boundary.plot(ax=ax,color='#b8b2a4',lw=.45)
T[T['in']].boundary.plot(ax=ax,color='#3d7a5a',lw=.7,alpha=.55)
T[~T['in']].boundary.plot(ax=ax,color='#9aa',lw=.4,ls=(0,(2,2)),alpha=.5)
mh.boundary.plot(ax=ax,color='#1f2a30',lw=1.4)
sites=[('Loni Devkar\n(Indapur, Pune)',74.86,18.13),('Datli & Musalgaon\n(Sinnar, Nashik)',74.03,19.87),('VNMKV lysimeter site\n(Parbhani)',76.78,19.26)]
for n,x,y in sites:
    ax.plot(x,y,marker='o',ms=8,mfc='#c8553d',mec='white',mew=1.4,zorder=6)
    ax.annotate(n,(x,y),xytext=(9,-4),textcoords='offset points',fontsize=8.5,color='#1f2a30',va='top',zorder=7,path_effects=[pe.withStroke(linewidth=3,foreground='white')])
for nm,x,y in [('Mumbai',72.88,19.08),('Pune',73.86,18.52),('Nagpur',79.09,21.15),('Aurangabad',75.34,19.88),('Nashik',73.79,20.0),('Kolhapur',74.24,16.70),('Amravati',77.75,20.93),('Solapur',75.91,17.66)]:
    ax.plot(x,y,marker='s',ms=3.5,color='#1f2a30',zorder=5)
    ax.text(x+.07,y+.07,nm,fontsize=7.5,color='#4a5560',style='italic',zorder=5,path_effects=[pe.withStroke(linewidth=2.5,foreground='white')])
ax.text(72.62,17.3,'Arabian Sea',fontsize=10,color='#6f8b99',style='italic',rotation=90)
for nm,x,y in [('GUJARAT',73.0,21.75),('MADHYA PRADESH',76.4,22.0),('TELANGANA',78.6,18.0),('KARNATAKA',75.6,15.85),('CHHATTISGARH',80.85,20.6)]:
    ax.text(x,y,nm,fontsize=7.5,color='#9a9384',ha='center',rotation=90 if nm=='CHHATTISGARH' else 0)
ax.set_xlim(72.4,81.1); ax.set_ylim(15.5,22.2); ax.set_aspect(1/np.cos(np.radians(19)))
ax.set_xlabel('');ax.set_ylabel('');ax.set_xticks(range(73,81)); ax.set_yticks(range(16,23))
ax.set_xticklabels([f'{i}°E' for i in range(73,81)],fontsize=8,color='#555'); ax.set_yticklabels([f'{i}°N' for i in range(16,23)],fontsize=8,color='#555')
for s in ax.spines.values(): s.set_color('#999'); s.set_lw(.6)
# scale bar 100 km
km=100/(111.32*np.cos(np.radians(16))); x0,y0=79.0,15.8
ax.plot([x0,x0+km],[y0,y0],color='#1f2a30',lw=3,solid_capstyle='butt'); ax.plot([x0,x0+km/2],[y0,y0],color='white',lw=1.6,solid_capstyle='butt')
ax.text(x0,y0+.08,'0',fontsize=7.5,ha='center'); ax.text(x0+km,y0+.08,'100 km',fontsize=7.5,ha='center')
ax.annotate('N',xy=(80.8,17.4),xytext=(80.8,16.95),ha='center',fontsize=11,fontweight='bold',arrowprops=dict(arrowstyle='-|>',color='#1f2a30',lw=1.4))
# legend
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
h=[Line2D([],[],color='#1f2a30',lw=1.4,label='Maharashtra boundary'),Line2D([],[],color='#b8b2a4',lw=.8,label=f'District boundaries ({len(Dm)})'),
   Patch(fc='none',ec='#3d7a5a',lw=.9,label=f'0.5° processing tiles in state ({int(T["in"].sum())})'),Patch(fc='none',ec='#9aa',ls='--',lw=.6,label=f'Tiles outside state, skipped ({int((~T["in"]).sum())})'),
   Line2D([],[],marker='o',ls='',ms=7,mfc='#c8553d',mec='white',label='Ground-truth and validation sites'),Line2D([],[],marker='s',ls='',ms=4,color='#1f2a30',label='Cities')]
ax.legend(handles=h,loc='upper left',bbox_to_anchor=(1.03,0.56),fontsize=7.8,frameon=True,framealpha=.95,edgecolor='#ccc',title='Legend',title_fontsize=8.5)
# inset
ia=fig.add_axes([0.765,0.58,0.2,0.3]); S.plot(ax=ia,color='#e3dfd5',edgecolor='white',lw=.3); mh.plot(ax=ia,color='#3d7a5a'); ia.set_axis_off(); ia.set_xlim(67.5,98); ia.set_ylim(6.5,37.5)
ia.set_title('Location in India',fontsize=9,color='#555')
fig.text(0.045,0.955,'Study area: Maharashtra, water year 2025–26 (June 2025 – May 2026)',fontsize=14,fontweight='bold',color='#1f2a30')
fig.text(0.045,0.925,'Sentinel-2 processed in 0.5° tiles at 20 m; CHIRPS rainfall at 0.05°. Ground sites calibrate and check the irrigated / rainfed rules.',fontsize=9,color='#4a5560')
fig.text(0.045,0.022,'Boundaries: geoBoundaries (gbOpen, CC BY 4.0), for display only. Site positions approximate. Projection: WGS 84 (EPSG:4326).',fontsize=7.5,color='#777')
fig.text(0.975,0.022,'Somdeep Kundu, RuDRA Lab, C-TARA, IIT Bombay',fontsize=7.5,color='#777',ha='right')
ax.set_xlabel('');ax.set_ylabel('')
fig.savefig('maharashtra_study_area.png',dpi=200)
