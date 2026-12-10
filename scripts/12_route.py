"""Door-to-campus travel time per rent cell: walking (OSM) + public transport (GTFS).
Profile Connection Scan, backward in time: for every stop, Pareto set of (departure, arrival at destination).
"""
import os, pickle, yaml, numpy as np, pandas as pd, numba as nb
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra, connected_components
from scipy.spatial import cKDTree
from pyproj import Transformer
exec(open('scripts/_cfg.py').read()); INF=10**9; V=cfg['walk_speed_mps']
DID=os.environ.get('DEST',cfg['destinations'][0]['id']); dest=next(d for d in cfg['destinations'] if d['id']==DID); PRIMARY=(dest is cfg['destinations'][0]); print('destination',dest['name'])
dx,dy=Transformer.from_crs(4326,3035,always_xy=True).transform(dest['lon'],dest['lat'])
# ---- walking graph (largest connected component)
g=pickle.load(open(OUT+'walk_graph.pkl','rb')); N=len(g['x'])
A=csr_matrix((np.r_[g['L'],g['L']],(np.r_[g['a'],g['b']],np.r_[g['b'],g['a']])),shape=(N,N))
nc,lab=connected_components(A,directed=False); big=np.argmax(np.bincount(lab)); keep=np.where(lab==big)[0]
print('graph nodes',N,'largest component',len(keep))
remap=-np.ones(N,int); remap[keep]=np.arange(len(keep)); X,Y=g['x'][keep],g['y'][keep]
m=(remap[g['a']]>=0)&(remap[g['b']]>=0); a,b,L=remap[g['a'][m]],remap[g['b'][m]],g['L'][m]; N=len(keep)
A=csr_matrix((np.r_[L,L],(np.r_[a,b],np.r_[b,a])),shape=(N,N)); tree=cKDTree(np.c_[X,Y])
def snap(px,py): d,i=tree.query(np.c_[px,py]); return i,d
# ---- cells
cells=pd.read_pickle(OUT+'rent_area_100m.pkl').reset_index(drop=True)
cn,cs=snap(cells.x.values,cells.y.values)
dn,ds=snap([dx],[dy]); dn=int(dn[0]); ds=float(ds[0]); print('destination snapped',round(ds),'m')
# campus area (optional): arriving at any walkable node inside the polygon counts as arrived
inside=np.array([],int); _af=f"destinations/{CITY}_{DID}.geojson"
if os.path.exists(_af):
    import json as _j, shapely
    from shapely.geometry import shape as _shape
    from shapely.ops import transform as _tf
    _geom=_tf(Transformer.from_crs(4326,3035,always_xy=True).transform,_shape(_j.load(open(_af))['features'][0]['geometry']))
    inside=np.where(shapely.contains_xy(_geom,X,Y))[0]
    if len(inside)==0: inside=np.where(shapely.contains_xy(_geom.buffer(30),X,Y))[0]
    print('campus area %.0f m2, walkable nodes inside: %d'%(_geom.area,len(inside)))
# ---- stops & connections
stt=pd.read_pickle(OUT+'clip_stop_times.pkl'); stops=pd.read_pickle(OUT+'clip_stops.pkl')
stops=stops[stops.stop_id.isin(stt.stop_id.unique())].reset_index(drop=True); sidx={s:i for i,s in enumerate(stops.stop_id)}; S=len(stops)
sn,sd=snap(stops.x.values,stops.y.values)
stt['s']=stt.stop_id.map(sidx); stt['trip']=pd.factorize(stt.trip_id)[0]
nxt=stt.groupby('trip_id').shift(-1)
c=pd.DataFrame(dict(u=stt.s.values,v=nxt.s.values,dep=stt.dep.values,arr=nxt.arr.values,trip=stt.trip.values,seq=stt.seq.values)).dropna()
c=c.astype(int); c=c[(c.arr>=c.dep)&(c.u!=c.v)]
T0,T1=7*3600+30*60,12*3600+30*60; c=c[(c.dep>=T0)&(c.dep<=T1)].sort_values(['dep','seq'],ascending=[False,False])
print('connections',len(c),'stops',S)
# ---- walking distances: destination, cells->stops, stop->stop
def lim_dij(src_nodes,limit):
    return dijkstra(A,directed=False,indices=src_nodes,limit=limit)
if len(inside): dd=dijkstra(A,directed=False,indices=inside,limit=6000,min_only=True); ds=0.0   # campus area -> all nodes (nearest entry)
else: dd=lim_dij(dn,6000)                              # destination point -> all nodes (walk-only + egress)
walk_only=(dd[cn]+cs+ds)/V; walk_only[dd[cn]==np.inf]=np.inf
egress=np.full(S,INF,np.int64); e=dd[sn]; ok=(e<=cfg['max_access_walk_m']); egress[ok]=((e[ok]+sd[ok]+ds)/V).astype(int)
print('stops with walk egress <=%dm:'%cfg['max_access_walk_m'],int(ok.sum()))
def sparse_walk(src_nodes,src_snap,limit,batch=40):
    un,inv=np.unique(src_nodes,return_inverse=True); rows=[];cols=[];w=[]
    # stop nodes may be shared by several stops -> expand by node
    order=np.argsort(sn); snodes=sn[order]
    for i in range(0,len(un),batch):
        D=lim_dij(un[i:i+batch],limit)
        for k,nd in enumerate(un[i:i+batch]):
            row=D[k,snodes]; j=np.where(row<=limit)[0]
            rows.append(np.full(len(j),i+k)); cols.append(order[j]); w.append(row[j])
    rows=np.concatenate(rows);cols=np.concatenate(cols);w=np.concatenate(w)
    return un,inv,rows,cols,w
un,inv,r,cc,w=sparse_walk(cn,cs,cfg['max_access_walk_m'])
# per cell list: all (stop, time)
bynode={}
import collections
tmp=collections.defaultdict(list)
for ri,ci,wi in zip(r,cc,w): tmp[ri].append((ci,wi))
acc_off=[0];acc_s=[];acc_t=[]
for i in range(len(cells)):
    for s,wi in tmp.get(inv[i],[]): acc_s.append(s); acc_t.append(int((wi+cs[i]+sd[s])/V))
    acc_off.append(len(acc_s))
acc_off=np.array(acc_off);acc_s=np.array(acc_s,np.int64);acc_t=np.array(acc_t,np.int64)
print('access links',len(acc_s),'cells with >=1 stop within reach',int((np.diff(acc_off)>0).sum()),'of',len(cells))
un2,inv2,r2,c2,w2=sparse_walk(sn,sd,cfg['max_transfer_walk_m'])
tr2=collections.defaultdict(list)
for ri,ci,wi in zip(r2,c2,w2): tr2[ri].append((ci,wi))
t_off=[0];t_to=[];t_w=[]
for s in range(S):
    for o,wi in tr2.get(inv2[s],[]):
        if o!=s: t_to.append(o); t_w.append(int((wi+sd[s]+sd[o])/V))
    t_off.append(len(t_to))
t_off=np.array(t_off);t_to=np.array(t_to,np.int64);t_w=np.array(t_w,np.int64); print('transfer links',len(t_to))
# ---- profile CSA
cu,cv,cdp,car,ctr=[c[k].values.astype(np.int64) for k in ('u','v','dep','arr','trip')]
cap=np.bincount(cu,minlength=S)+1; off=np.r_[0,np.cumsum(cap)]
@nb.njit(cache=True)
def ev(off,cnt,Pd,Pa,s,t):
    lo,hi=0,cnt[s]            # number of entries with dep>=t (dep descending)
    while lo<hi:
        mid=(lo+hi)//2
        if Pd[off[s]+mid]>=t: lo=mid+1
        else: hi=mid
    return 10**9 if lo==0 else Pa[off[s]+lo-1]
@nb.njit(cache=True)
def build(cu,cv,cdp,car,ctr,egress,t_off,t_to,t_w,off,S,minT):
    Pd=np.zeros(off[-1],np.int64);Pa=np.zeros(off[-1],np.int64);cnt=np.zeros(S,np.int64)
    tau=np.full(ctr.max()+1,10**9,np.int64)
    for i in range(len(cu)):
        u,v,d,a,tp=cu[i],cv[i],cdp[i],car[i],ctr[i]
        T=tau[tp]
        if egress[v]<10**9: T=min(T,a+egress[v])
        T=min(T,ev(off,cnt,Pd,Pa,v,a+minT))
        for k in range(t_off[v],t_off[v+1]): T=min(T,ev(off,cnt,Pd,Pa,t_to[k],a+t_w[k]+minT))
        tau[tp]=T
        if T<10**9:
            n=cnt[u]
            if n==0 or T<Pa[off[u]+n-1]:
                if n>0 and Pd[off[u]+n-1]==d: Pa[off[u]+n-1]=T
                else: Pd[off[u]+n]=d;Pa[off[u]+n]=T;cnt[u]=n+1
    return Pd,Pa,cnt
Pd,Pa,cnt=build(cu,cv,cdp,car,ctr,egress,t_off,t_to,t_w,off,S,cfg['min_transfer_s']); print('profile entries',int(cnt.sum()))
deps=np.arange(T0,9*3600+1,cfg['departures_every_min']*60)
@nb.njit(cache=True)
def query(acc_off,acc_s,acc_t,walk_only,deps,off,cnt,Pd,Pa):
    n=len(acc_off)-1; out=np.full((n,len(deps)),np.inf); tr=np.full((n,len(deps)),np.inf)
    for i in range(n):
        for j in range(len(deps)):
            t0=deps[j]; best=10**9
            for k in range(acc_off[i],acc_off[i+1]):
                r=ev(off,cnt,Pd,Pa,acc_s[k],t0+acc_t[k])
                if r<best: best=r
            if best<10**9: tr[i,j]=best-t0
            out[i,j]=min(tr[i,j],walk_only[i])
    return out,tr
TT,TR=query(acc_off,acc_s,acc_t,np.where(np.isfinite(walk_only),walk_only,np.inf),deps,off,cnt,Pd,Pa)
cells['snap_m']=cs; cells['walk_only_min']=walk_only/60
cells['n_deps_reach']=np.isfinite(TT).sum(1); cells['n_deps']=len(deps)
Tm=np.where(np.isfinite(TT),TT,np.nan)
cells['tt_median_min']=np.where(np.isfinite(TT).sum(1)>len(deps)/2, np.nanmedian(np.where(np.isfinite(TT),TT,np.inf),axis=1)/60,np.nan)
with np.errstate(all='ignore'):
    cells['tt_median_min']=np.where(np.isfinite(cells.tt_median_min),cells.tt_median_min,np.nan)
cells['tt_p25_min']=np.nanpercentile(np.where(np.isfinite(TT),TT,np.nan),25,axis=1)/60 if False else np.nan
cells['transit_used_share']=np.isfinite(TR).mean(1)
cells.to_pickle(f'{OUT}cells_tt_{DID}.pkl')
if PRIMARY: cells.to_pickle(OUT+'cells_tt.pkl'); cells.drop(columns=['x','y']).to_csv(OUT+'cells_tt.csv',index=False)
print(cells[['rent','tt_median_min','walk_only_min','n_deps_reach','snap_m']].describe().round(1))
print('cells without usable time:',int(cells.tt_median_min.isna().sum()),'of',len(cells))
if PRIMARY: pickle.dump(dict(acc_off=acc_off,acc_s=acc_s,acc_t=acc_t,t_off=t_off,t_to=t_to,t_w=t_w,egress=egress,walk_only=walk_only,
  cu=cu,cv=cv,cdp=cdp,car=car,ctr=ctr,S=S,deps=deps,TT=TT,minT=cfg['min_transfer_s'],stop_name=stops.stop_name.values),open(OUT+'route_inputs.pkl','wb'))
