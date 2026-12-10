import pandas as pd, numpy as np
G='data/raw/gtfs/x/'
cal=pd.read_csv(G+'calendar.txt',dtype=str); cd=pd.read_csv(G+'calendar_dates.txt',dtype=str)
print('calendar rows',len(cal),'start',cal.start_date.min(),'..',cal.start_date.max(),'| end',cal.end_date.min(),'..',cal.end_date.max())
print('calendar_dates rows',len(cd),'range',cd.date.min(),cd.date.max(),cd.exception_type.value_counts().to_dict())
tr=pd.read_csv(G+'trips.txt',dtype=str,usecols=['route_id','service_id','trip_id']); print('trips',len(tr))
ag=pd.read_csv(G+'agency.txt',dtype=str); print('agencies',len(ag))
st=pd.read_csv(G+'stops.txt',dtype={'stop_id':str,'parent_station':str},usecols=['stop_id','stop_name','stop_lat','stop_lon','location_type','parent_station'])
print('stops',len(st))
# count active services per date in candidate window
cal['sd']=pd.to_datetime(cal.start_date); cal['ed']=pd.to_datetime(cal.end_date)
days=['monday','tuesday','wednesday','thursday','friday','saturday','sunday']
rng=pd.date_range('2026-12-01','2027-12-31')
rows=[]
add=cd[cd.exception_type=='1'].groupby('date').service_id.apply(set).to_dict(); rem=cd[cd.exception_type=='2'].groupby('date').service_id.apply(set).to_dict()
cnt=tr.service_id.value_counts()
for d in rng:
    k=d.strftime('%Y%m%d'); c=cal[(cal.sd<=d)&(cal.ed>=d)&(cal[days[d.weekday()]]=='1')]
    s=set(c.service_id)|add.get(k,set()); s-=rem.get(k,set())
    rows.append((d.date(),days[d.weekday()][:3],len(s),int(cnt.reindex(list(s)).fillna(0).sum())))
r=pd.DataFrame(rows,columns=['date','dow','services','trips'])
print('\nweekly pattern, trips per day (sample weeks):')
for w in ['2026-12-07','2026-12-14','2026-12-21','2027-01-11','2027-03-08','2027-06-14','2027-10-11']:
    print(r[(r.date>=pd.Timestamp(w).date())&(r.date<pd.Timestamp(w).date()+pd.Timedelta(days=7))].to_string(header=False,index=False)); print()
r.to_csv('data/raw/gtfs_daily_trips.csv',index=False)
last=r[r.trips>0].date.max(); print('last date with any service:',last,'| first:',r[r.trips>0].date.min())
sm=r[(r.dow=='tue')&(r.trips>0)]; print('median Tuesday trips',sm.trips.median())
