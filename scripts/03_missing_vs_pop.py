import yaml, numpy as np, pandas as pd
from pyproj import Transformer
exec(open('scripts/_cfg.py').read())
dx,dy=Transformer.from_crs(4326,3035,always_xy=True).transform(cfg['destinations'][0]['lon'],cfg['destinations'][0]['lat'])
rad=cfg['study_area']['radius_km']*1000
p=pd.read_csv('data/raw/zensus_pop/x/Zensus2022_Bevoelkerungszahl_100m-Gitter.csv',sep=';',dtype=str,keep_default_na=False)
print(list(p.columns)); idc=p.columns[0]; xc=[c for c in p.columns if c.startswith('x_')][0]; yc=[c for c in p.columns if c.startswith('y_')][0]
pc=[c for c in p.columns if c not in (idc,xc,yc)]; print(pc)
p['x']=p[xc].astype(float); p['y']=p[yc].astype(float)
p=p[np.hypot(p.x-dx,p.y-dy)<=rad].copy()
p['pop']=pd.to_numeric(p[pc[0]],errors='coerce')
r=pd.read_pickle(OUT+'rent_area_100m.pkl')
m=p.merge(r[[r.columns[0],'rent']],left_on=idc,right_on=r.columns[0],how='left',suffixes=('','_r'))
print('populated cells in area',len(p),'| with rent',int(m.rent.notna().sum()),'| populated but NO rent',int(m.rent.isna().sum()),f'({m.rent.isna().mean():.1%})')
print('pop in area',int(p['pop'].sum()),'| pop in cells without rent',int(m.loc[m.rent.isna(),'pop'].sum()))
print('pop of no-rent cells:',m.loc[m.rent.isna(),'pop'].describe().round(1).to_dict())
print('rent cells NOT in population file:',int((~r[r.columns[0]].isin(p[idc])).sum()))
m['d']=np.hypot(m.x-dx,m.y-dy)/1000
print(m.groupby(pd.cut(m.d,[0,2,5,10,15,25]),observed=True).agg(populated=('pop','size'),with_rent=('rent',lambda s:s.notna().sum())).assign(share=lambda t:(t.with_rent/t.populated).round(3)))
