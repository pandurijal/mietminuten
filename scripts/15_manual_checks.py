exec(open('scripts/_cfg.py').read())
import pickle, numpy as np, pandas as pd
from pyproj import Transformer
R=pickle.load(open(OUT+'route_inputs.pkl','rb')); c=pd.read_pickle(OUT+'cells_tt.pkl')
c['d_km']=np.hypot(c.x-DX,c.y-DY)/1000
# walking detour check: walk-only time (network) vs straight line at 1.25 m/s, cells where walking is feasible
w=c[np.isfinite(c.walk_only_min)]; ratio=(w.walk_only_min*60*1.25)/(w.d_km*1000)
print('network/straight-line walking distance, quantiles (n=%d):'%len(w),ratio.quantile([.05,.25,.5,.75,.95]).round(2).to_dict())
lon,lat=Transformer.from_crs(3035,4326,always_xy=True).transform(c.x.values,c.y.values); c['lat']=lat; c['lon']=lon
rng=np.random.default_rng(7); rows=[]
for lo,hi in [(0,2),(2,5),(5,10),(10,18),(18,25)]:
    ix=c[(c.d_km>lo)&(c.d_km<=hi)&c.tt_median_min.notna()].index; rows+=list(rng.choice(ix,2,replace=False))
o=c.loc[rows,['lat','lon','d_km','tt_median_min','walk_only_min','rent']].round({'lat':5,'lon':5,'d_km':1,'tt_median_min':0,'walk_only_min':0,'rent':2})
print(o.to_string(index=False)); o.to_csv(OUT+'manual_check_cells.csv',index=False)
