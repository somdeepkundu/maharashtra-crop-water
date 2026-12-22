# Methodology diagram for the 2018-19 vs 2023-24 comparison note.
INK='#2d3142';MUT='#4f5d75';ACC='#bf4520';LINE='#bfc0c0'
S="Inter, sans-serif";M="DejaVu Sans Mono, monospace"
W,H=1280,500
o=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W*2}" height="{H*2}">',
   f'<rect width="100%" height="100%" fill="#f5f5f5"/>',
   f'<defs><marker id="a" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0 L8,4 L0,8 z" fill="{MUT}"/></marker></defs>']
def box(x,y,w,h,title,lines,focal=False,num=None):
    c=ACC if focal else INK
    fill='rgba(191,69,32,0.07)' if focal else '#ffffff'
    o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{fill}" stroke="{c}" stroke-width="1"/>')
    if num: o.append(f'<text x="{x+12}" y="{y+18}" font-family="{M}" font-size="9" fill="{ACC if focal else MUT}" letter-spacing="1.2">{num}</text>')
    o.append(f'<text x="{x+12}" y="{y+(38 if num else 24)}" font-family="{S}" font-size="13" font-weight="600" fill="{c}">{title}</text>')
    for i,l in enumerate(lines):
        o.append(f'<text x="{x+12}" y="{y+(58 if num else 44)+i*16}" font-family="{M}" font-size="10" fill="{MUT}">{l}</text>')
def arr(x1,y1,x2,y2):
    o.append(f'<path d="M{x1},{y1} L{x2},{y2}" stroke="{MUT}" stroke-width="1" fill="none" marker-end="url(#a)"/>')
def elbow(x1,y1,x2,y2):
    xm=(x1+x2)/2
    o.append(f'<path d="M{x1},{y1} L{xm},{y1} L{xm},{y2} L{x2},{y2}" stroke="{MUT}" stroke-width="1" fill="none" marker-end="url(#a)"/>')
# shared inputs
box(40,190,190,110,'Open data',['Sentinel-2, 2018–2024','CHIRPS daily rain','WorldCover cropland'],num='01')
# lane labels
o.append(f'<text x="280" y="56" font-family="{M}" font-size="9" fill="{ACC}" letter-spacing="1.6">DRY-SEASON GREENNESS METHOD (THIS STUDY)</text>')
o.append(f'<text x="280" y="306" font-family="{M}" font-size="9" fill="{MUT}" letter-spacing="1.6">SEASON-COUNT METHOD (CRC/MRSAC)</text>')
# top lane
box(280,70,210,110,'Dry windows',['late Rabi: 15 Feb–31 Mar','Summer: Apr–May','S2 surface reflectance'],num='02')
box(530,70,230,110,'Watered-crop test',['p90 NDVI ≥ 0.5','and window rain &lt; 30 mm','in either window'],focal=True,num='03')
box(800,70,170,110,'Classes',['pass → irrigated','fail → rainfed'],num='04')
# bottom lane
box(280,320,210,110,'Season detection',['Kharif, Rabi, Summer','NDVI peak ≥ 0.4','rise ≥ 0.2 over minimum'],num='02')
box(530,320,230,110,'Count seasons',['no water or rain check','S2 top-of-atmosphere','with Cloud Score+'],num='03')
box(800,320,170,110,'Classes',['2+ seasons → irrigated','Kharif only → rainfed'],num='04')
# merge
box(1030,190,210,110,'District sums',['FAO GAUL districts, 30 m','2018–19 → 2023–24','transition, official NIA'],num='05')
elbow(230,235,280,125);elbow(230,255,280,375)
arr(490,125,530,125);arr(760,125,800,125)
arr(490,375,530,375);arr(760,375,800,375)
elbow(970,125,1030,235);elbow(970,375,1030,255)
o.append(f'<line x1="40" y1="462" x2="1240" y2="462" stroke="rgba(45,49,66,0.12)"/>')
o.append(f'<text x="40" y="486" font-family="{S}" font-style="italic" font-size="12" fill="{MUT}">Both methods share the inputs and the district sums; they differ in how a cropland pixel is called irrigated (step 03).</text>')
o.append('</svg>')
open('comparison-methodology.svg','w').write('\n'.join(o))
