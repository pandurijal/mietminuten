exec(open('scripts/_cfg.py').read())
import pandas as pd, numpy as np
from pyproj import Transformer
c=pd.read_pickle(OUT+'cells_tt.pkl'); dx,dy=DX,DY
c['d_km']=np.hypot(c.x-dx,c.y-dy)/1000
print(c.groupby(pd.cut(c.d_km,[0,1,2,3,5,8,12,18,25]),observed=True).agg(n=('rent','size'),tt_med=('tt_median_min','median'),tt_p10=('tt_median_min',lambda s:s.quantile(.1)),tt_p90=('tt_median_min',lambda s:s.quantile(.9)),nan=('tt_median_min',lambda s:s.isna().sum()),reach=('n_deps_reach','mean')).round(1))
# speed implied
c['kmh']=c.d_km/(c.tt_median_min/60); print('implied door-to-door km/h quantiles',c.kmh.quantile([.05,.25,.5,.75,.95]).round(1).to_dict())
print(c[c.d_km<4].sort_values('tt_median_min',ascending=False).head(5)[['d_km','tt_median_min','walk_only_min','n_deps_reach','snap_m']].round(1))
# Hbf-nearest cell
hx,hy=Transformer.from_crs(4326,3035,always_xy=True).transform(7.7689,49.4447); k=np.hypot(c.x-hx,c.y-hy).nsmallest(3).index
print('near Hbf:',c.loc[k,['tt_median_min','walk_only_min','n_deps_reach']].round(1).to_dict('records'))
