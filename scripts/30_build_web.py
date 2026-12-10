import os, json, glob, numpy as np, pandas as pd
from pyproj import Transformer
exec(open('scripts/_cfg.py').read())
sc=cfg['scoring']; D=cfg['destinations']
base=pd.read_pickle(f"{OUT}cells_tt_{D[0]['id']}.pkl")
tt={d['id']:pd.read_pickle(f"{OUT}cells_tt_{d['id']}.pkl").set_index('GITTER_ID_100m').tt_median_min for d in D}
base=base.set_index('GITTER_ID_100m'); df=base[['x','y','rent','werterlaeuternde_Zeichen']].copy()
for d in D: df['tt_'+d['id']]=tt[d['id']]
df=df.dropna(subset=['rent']); df=df[df[['tt_'+d['id'] for d in D]].notna().any(axis=1)].copy()
t3=Transformer.from_crs(4326,3035,always_xy=True); hx,hy=t3.transform(cfg['city_centre']['lon'],cfg['city_centre']['lat'])
df['d_centre']=np.hypot(df.x-hx,df.y-hy)/1000
pr=lambda s:s.rank(pct=True)                       # percentile rank within the study area, 0..1
for d in D:
    k=d['id']; df['sc_'+k]=100*(sc['rent']*(1-pr(df.rent))+sc['travel_time']*(1-pr(df['tt_'+k]))+sc['centre_distance']*(1-pr(df.d_centre)))
lon,lat=Transformer.from_crs(3035,4326,always_xy=True).transform(df.x.values,df.y.values)
def n(v,r): return None if pd.isna(v) else round(float(v),r)
rows=[]
for i,(idx,r) in enumerate(df.iterrows()):
    row=[round(float(lat[i]),5),round(float(lon[i]),5),round(float(r.rent),2),int(r.werterlaeuternde_Zeichen=='KLAMMERN'),round(float(r.d_centre),1)]
    for d in D: row+=[n(r['tt_'+d['id']],1),None if pd.isna(r['tt_'+d['id']]) else int(round(r['sc_'+d['id']]))]
    rows.append(row)
def area(d):
    f=f"destinations/{CITY}_{d['id']}.geojson"
    if not os.path.exists(f): return None
    g=json.load(open(f))['features'][0]['geometry']; polys=g['coordinates'] if g['type']=='MultiPolygon' else [g['coordinates']]
    return [[[round(y,5),round(x,5)] for x,y in poly[0]] for poly in polys]   # outer rings as [lat, lon]
dests=[dict(id=d['id'],name=d['name'],short=d['short'],lat=d['lat'],lon=d['lon'],area=area(d),tt_max=float(df['tt_'+d['id']].max()),n_no_route=int(tt[d['id']].isna().sum())) for d in D]
meta=dict(city=dict(id=CITY,name=cfg['name']),destinations=dests,service_date=cfg['service_date'],window=cfg['time_window'],radius_km=cfg['study_area']['radius_km'],n_cells=len(rows),n_area=len(base),
  rent_min=float(df.rent.min()),rent_max=float(df.rent.max()),scoring=sc,centre_name=cfg['city_centre']['name'],
  layout='cell = [lat, lon, rent, uncertain, km_to_centre] + [minutes, score] per destination, in destination order')
import os; os.makedirs('web/data',exist_ok=True)
json.dump(dict(meta=meta,cells=rows),open(f'web/data/{CITY}.json','w'),separators=(',',':'))
# index of every city that has been built
idx=[]
for p in sorted(glob.glob('web/data/*.json')):
    m=json.load(open(p))['meta']; idx.append(dict(id=m['city']['id'],name=m['city']['name'],file='data/'+os.path.basename(p)))
json.dump(idx,open('web/cities.json','w'),indent=1)
for d in D:
    s=df['sc_'+d['id']].dropna(); print(CITY,d['id'],'class counts (not,less,okay,rec):',np.bincount(np.digitize(s,sorted(sc['classes'])),minlength=4).tolist())
print(len(rows),'cells; cities index:',[c['id'] for c in idx])
