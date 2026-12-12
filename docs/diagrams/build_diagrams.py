HEAD=open('/home/claude/dd/skills/diagram-design/assets/template.html').read()
pre,post=HEAD.split('<div class="frame">')[0],None
def page(slug,eyebrow,h1,vb_w,vb_h,body,title,desc):
    css=pre.replace('<title>Diagram</title>',f'<title>{title}</title>').replace('min-width: 960px',f'min-width: {vb_w}px')
    return css+f'''<div class="frame">
    <p class="eyebrow">{eyebrow}</p>
    <h1>{h1}</h1>
    <div class="diagram-container">
      <svg viewBox="0 0 {vb_w} {vb_h}" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="{slug}-title {slug}-desc">
        <title id="{slug}-title">{title}</title>
        <desc id="{slug}-desc">{desc}</desc>
        <rect width="100%" height="100%" fill="#f5f5f5"/>
{body}
      </svg>
    </div>
  </div>
</body>
</html>
'''
INK='#2d3142';MUT='#4f5d75';ACC='#bf4520';SOFT='#5a6580'
SANS="'Geist', system-ui, sans-serif";MONO="'Geist Mono', ui-monospace, monospace";SERIF="'Instrument Serif', serif"
# ---------- Steps ----------
steps=[('data','Open data','S2',['Sentinel-2, CHIRPS,','WorldCover; 2019–2026']),
('pre','Preprocess','SCL',['SCL cloud mask,','monthly medians']),
('idx','Indices','NDWI',['NDVI, NDWI, OPTRAM soil','moisture; dry months']),
('crop','Cropland and seasons','NSA',['NDVI amplitude ≥ 0.25;','net, gross sown, CI']),
('irr','Irrigated vs rainfed','IRR',['crop stays green and wet','through dry months']),
('out','Checks and outputs','QA',['govt stats, field sites;','maps, tables, report'])]
n=len(steps); sw=184; start=(1280-n*sw)//2
rails=[];nums=[];meds=[];tags=[];copy=[];guides=[]
for i,(k,t,tag,d) in enumerate(steps):
    x=start+i*sw; cx=x+sw//2; f=(k=='irr')
    fill='rgba(191,69,32,0.08)' if f else ('rgba(45,49,66,0.05)' if i%2==0 else 'rgba(45,49,66,0.09)')
    rails.append(f'<rect x="{x}" y="240" width="{sw}" height="48" fill="{fill}" data-role="rail" data-step="{k}" data-index="{i+1}"'+(' data-focal="true"' if f else '')+'/>')
    if f: rails.append(f'<line x1="{x}" y1="240" x2="{x+sw}" y2="240" stroke="{ACC}" stroke-width="1"/><line x1="{x}" y1="288" x2="{x+sw}" y2="288" stroke="{ACC}" stroke-width="1"/>')
    nums.append(f'<text x="{cx}" y="164" fill="{ACC if f else MUT}" data-role="number" data-step="{k}">{i+1:02d}</text>')
    guides.append(f'<line x1="{cx}" y1="184" x2="{cx}" y2="220" stroke="{ACC if f else "#bfc0c0"}" stroke-width="1"/>')
    meds.append(f'<circle cx="{cx}" cy="264" r="36" stroke="none"/>')
    meds.append(f'<circle cx="{cx}" cy="264" r="36" '+(f'fill="rgba(191,69,32,0.08)" stroke="{ACC}" data-role="medallion" data-step="{k}" data-focal="true"' if f else f'stroke="{INK}" data-role="medallion" data-step="{k}"')+'/>')
    tags.append(f'<text x="{cx}" y="268" fill="{ACC if f else INK}" font-family="{MONO}" font-size="10" font-weight="600" text-anchor="middle" letter-spacing="0.06em">{tag}</text>')
    copy.append(f'<text x="{cx}" y="360" fill="{ACC if f else INK}" font-family="{SANS}" font-size="12" font-weight="600" text-anchor="middle">{t}</text>')
    for j,l in enumerate(d):
        copy.append(f'<text x="{cx}" y="{388+20*j}" fill="{MUT}" font-family="{MONO}" font-size="9" text-anchor="middle">{l}</text>')
body='<g transform="translate(0,-112)">\n        <g aria-hidden="true">\n'+'\n'.join(rails)+'\n        </g>\n'
body+='        <g aria-hidden="true">'+''.join(guides)+'</g>\n'
body+=f'        <g font-family="{MONO}" font-size="8" font-weight="600" letter-spacing="0.14em" text-anchor="middle">\n'+'\n'.join(nums)+'\n        </g>\n'
body+='        <g aria-hidden="true" fill="#f5f5f5" stroke-width="1">\n'+'\n'.join(meds)+'\n        </g>\n'
body+='\n'.join(tags)+'\n'+'\n'.join(copy)+'\n'
body+=f'<line x1="80" y1="452" x2="1200" y2="452" stroke="rgba(45,49,66,0.12)" stroke-width="1"/>'
body+=f'<text x="80" y="484" fill="{MUT}" font-family="{SERIF}" font-style="italic" font-size="14">Equal spacing shows order, not elapsed time. Stage 05 is the study\'s central result.</text>\n</g>\n'
open('methodology-steps.html','w').write(page('methodology-steps','Steps · Methodology','From open satellite data to irrigated and rainfed cropland',1280,400,body,'Methodology: six stages to irrigated vs rainfed','Six ordered stages from open data to outputs, with irrigated vs rainfed classification as the focal stage.'))
# ---------- Gantt ----------
import datetime as dt
D=lambda s: dt.date.fromisoformat(s)
t0=D('2026-12-09'); t1=D('2027-01-05'); days=(t1-t0).days; X=lambda s: 200+ (D(s)-t0).days*760/days
phases=[('SETUP',[('Repo, scripts, server','2026-12-09','2026-12-11',0,1)]),
('DATA',[('Rabi NDWI anomaly (GEE)','2026-12-11','2026-12-12',0,1),('CHIRPS rainfall','2026-12-11','2026-12-13',0,0),('Sentinel-2 2025–26','2026-12-11','2026-12-15',0,0),('Sentinel-2 baseline','2026-12-15','2026-12-22',0,0)]),
('ANALYSIS',[('Cropland and seasons','2026-12-15','2026-12-19',0,0),('OPTRAM soil moisture','2026-12-15','2026-12-18',0,0),('Irrigated vs rainfed','2026-12-19','2026-12-22',1,0),('Anomalies, validation','2026-12-22','2026-12-25',0,0)]),
('OUTPUTS',[('Maps and tables','2026-12-25','2026-12-28',0,0),('Report draft','2026-12-28','2027-01-01',0,0)])]
y=72; b=[]
for w in range(0,days+1,7):
    d=t0+dt.timedelta(days=w); x=200+w*760/days
    b.append(f'<line x1="{x:.1f}" y1="64" x2="{x:.1f}" y2="VBH" stroke="rgba(45,49,66,0.08)" stroke-width="1"/>')
    b.append(f'<text x="{x:.1f}" y="56" fill="{SOFT}" font-family="{MONO}" font-size="8" text-anchor="middle" letter-spacing="0.08em">{d.strftime("%d %b").upper()}</text>')
b.append(f'<line x1="200" y1="64" x2="960" y2="64" stroke="#bfc0c0" stroke-width="1"/>')
rows=[]
for ph,tasks in phases:
    h=24+40*len(tasks)
    rows.append(f'<rect x="12" y="{y}" width="944" height="{h-4}" rx="6" fill="rgba(45,49,66,0.02)" stroke="rgba(45,49,66,0.10)" stroke-width="1"/>')
    rows.append(f'<text x="24" y="{y+16}" fill="{MUT}" font-family="{MONO}" font-size="8" font-weight="600" letter-spacing="0.14em">{ph}</text>')
    yy=y+20
    for name,s,e,f,done in tasks:
        x0,x1=X(s),X(e)
        col=ACC if f else MUT
        fill='rgba(191,69,32,0.12)' if f else ('rgba(79,93,117,0.35)' if done else 'rgba(79,93,117,0.15)')
        rows.append(f'<text x="24" y="{yy+24}" fill="{ACC if f else INK}" font-family="{SANS}" font-size="11" font-weight="600">{name}</text>')
        rows.append(f'<rect x="{x0:.1f}" y="{yy+8}" width="{x1-x0:.1f}" height="24" rx="4" fill="{fill}" stroke="{col}" stroke-width="1"/>')
        yy+=40
    y+=h
xm=X('2027-01-04')
rows.append(f'<line x1="{xm:.1f}" y1="64" x2="{xm:.1f}" y2="{y}" stroke="{ACC}" stroke-width="1" stroke-dasharray="5,4"/>')
rows.append(f'<rect x="{xm-132:.1f}" y="{y+8}" width="126" height="14" rx="2" fill="#f5f5f5"/>')
rows.append(f'<text x="{xm-8:.1f}" y="{y+18}" fill="{ACC}" font-family="{MONO}" font-size="8" font-weight="600" text-anchor="end" letter-spacing="0.08em">REVIEW · 04 JAN</text>')
ly=y+48
leg=[f'<line x1="20" y1="{ly-14}" x2="940" y2="{ly-14}" stroke="rgba(45,49,66,0.12)" stroke-width="1"/>',
f'<rect x="20" y="{ly-6}" width="20" height="10" rx="2" fill="rgba(79,93,117,0.35)" stroke="{MUT}"/><text x="48" y="{ly+3}" fill="{MUT}" font-family="{MONO}" font-size="8">DONE</text>',
f'<rect x="100" y="{ly-6}" width="20" height="10" rx="2" fill="rgba(79,93,117,0.15)" stroke="{MUT}"/><text x="128" y="{ly+3}" fill="{MUT}" font-family="{MONO}" font-size="8">PLANNED</text>',
f'<rect x="196" y="{ly-6}" width="20" height="10" rx="2" fill="rgba(191,69,32,0.12)" stroke="{ACC}"/><text x="224" y="{ly+3}" fill="{MUT}" font-family="{MONO}" font-size="8">CENTRAL RESULT</text>',
f'<text x="940" y="{ly+3}" fill="{MUT}" font-family="{SERIF}" font-style="italic" font-size="13" text-anchor="end">Dates are targets; the baseline download sets the pace.</text>']
vbh=ly+24
body='\n'.join(b).replace('VBH',str(y))+'\n'+'\n'.join(rows)+'\n'+'\n'.join(leg)
open('timeline-gantt.html','w').write(page('timeline-gantt','Gantt · Phase 1 plan','Report draft by 31 December, review on 4 January',960,vbh,body,'Phase 1 timeline, December 2026 to January 2027','Eleven tasks in four phases from setup to the report draft, with irrigated vs rainfed as the central task and review on 4 January 2027.'))
print('ok',vbh)
