import yaml, numpy as np, pandas as pd
from pyproj import Transformer
exec(open('scripts/_cfg.py').read()); G='data/raw/gtfs/x/'; D=cfg['service_date'].replace('-','')
dx,dy=Transformer.from_crs(4326,3035,always_xy=True).transform(cfg['destinations'][0]['lon'],cfg['destinations'][0]['lat'])
cal=pd.read_csv(G+'calendar.txt',dtype=str); cd=pd.read_csv(G+'calendar_dates.txt',dtype=str)
dow=['monday','tuesday','wednesday','thursday','friday','saturday','sunday'][pd.Timestamp(cfg['service_date']).weekday()]
act=set(cal[(cal.start_date<=D)&(cal.end_date>=D)&(cal[dow]=='1')].service_id)
act|=set(cd[(cd.date==D)&(cd.exception_type=='1')].service_id); act-=set(cd[(cd.date==D)&(cd.exception_type=='2')].service_id)
tr=pd.read_csv(G+'trips.txt',dtype=str,usecols=['route_id','service_id','trip_id']); tr=tr[tr.service_id.isin(act)]
print('active services',len(act),'trips',len(tr))
st=pd.read_csv(G+'stops.txt',dtype=str,usecols=['stop_id','stop_name','stop_lat','stop_lon'])
x,y=Transformer.from_crs(4326,3035,always_xy=True).transform(st.stop_lon.astype(float).values,st.stop_lat.astype(float).values)
st['x'],st['y']=x,y; st=st[np.hypot(x-dx,y-dy)<=cfg['transit_buffer_km']*1000]; ids=set(st.stop_id); tids=set(tr.trip_id)
print('stops in buffer',len(st))
out=[]
import zipfile
zf=zipfile.ZipFile('data/raw/gtfs/gtfs.zip')
for ch in pd.read_csv(zf.open('stop_times.txt'),dtype=str,usecols=['trip_id','arrival_time','departure_time','stop_id','stop_sequence'],chunksize=3_000_000):
    out.append(ch[ch.trip_id.isin(tids)&ch.stop_id.isin(ids)])
stt=pd.concat(out); print('stop_times kept',len(stt))
def sec(s): 
    h,m,s2=s.str.split(':',expand=True).astype(int).values.T; return h*3600+m*60+s2
stt['arr']=sec(stt.arrival_time); stt['dep']=sec(stt.departure_time); stt['seq']=stt.stop_sequence.astype(int)
stt=stt.sort_values(['trip_id','seq'])[['trip_id','stop_id','seq','arr','dep']]
n=stt.groupby('trip_id').size(); stt=stt[stt.trip_id.isin(n[n>=2].index)]
stt.to_pickle(OUT+'clip_stop_times.pkl'); st.to_pickle(OUT+'clip_stops.pkl')
print('trips with >=2 stops in area',stt.trip_id.nunique(),'rows',len(stt))
