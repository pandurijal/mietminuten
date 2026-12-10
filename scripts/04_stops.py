exec(open('scripts/_cfg.py').read())
import pandas as pd, numpy as np
from pyproj import Transformer
s=pd.read_csv('data/raw/gtfs/x/stops.txt',dtype=str,usecols=['stop_id','stop_name','stop_lat','stop_lon','location_type'])
x,y=Transformer.from_crs(4326,3035,always_xy=True).transform(s.stop_lon.astype(float).values,s.stop_lat.astype(float).values)
dx,dy=DX,DY; s['d']=np.hypot(x-dx,y-dy)/1000
a=s[s.d<=25]; print('stops within 25 km:',len(a),'| 5 km:',int((s.d<=5).sum()),'| 1 km of campus:',int((s.d<=1).sum()))
print(a[a.d<=1].sort_values('d')[['stop_name','d']].head(8).round(2).to_string(index=False))
print(a[a.stop_name.str.contains('Kaiserslautern Hbf',na=False)][['stop_id','stop_name','location_type']].head(4))
