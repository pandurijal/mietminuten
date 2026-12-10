"""Independent check: forward earliest-arrival Connection Scan from selected cells, compared with the profile-scan medians."""
exec(open('scripts/_cfg.py').read())
import pickle, numpy as np, pandas as pd
R=pickle.load(open(OUT+'route_inputs.pkl','rb')); c=pd.read_pickle(OUT+'cells_tt.pkl')
INF=10**9; o=np.lexsort((R['cu']*0+np.arange(len(R['cu'])),R['cdp']))   # ascending departure (stable)
# for ascending scan we need within-trip order by sequence; profile data were sorted by (dep desc, seq desc) so reverse = (dep asc, seq asc)
o=np.arange(len(R['cu']))[::-1]
cu,cv,cd,ca,ct=[R[k][o] for k in('cu','cv','cdp','car','ctr')]
def forward(i,t0):
    arr=np.full(R['S'],INF); board={}
    for k in range(R['acc_off'][i],R['acc_off'][i+1]): arr[R['acc_s'][k]]=min(arr[R['acc_s'][k]],t0+R['acc_t'][k])
    # initial footpaths from access stops are covered by access links themselves (cell->every stop within 1.5 km)
    on=set(); best=INF
    for u,v,d,a,tp in zip(cu,cv,cd,ca,ct):
        if d<t0: continue
        if tp in on or arr[u]+ (R['minT'] if tp not in on else 0) <= d or (arr[u]<INF and arr[u]<=d and False):
            pass
        ok=(tp in on) or (arr[u]<INF and arr[u]+R['minT']<=d) or (arr[u]<INF and arr[u]<=d and u_is_access(i,u))
        if ok:
            on.add(tp)
            if a<arr[v]:
                arr[v]=a
                for k in range(R['t_off'][v],R['t_off'][v+1]):
                    w=R['t_to'][k]; arr[w]=min(arr[w],a+R['t_w'][k])
    for s in range(R['S']):
        if arr[s]<INF and R['egress'][s]<INF: best=min(best,arr[s]+R['egress'][s])
    return best
_acc={}
def u_is_access(i,u):
    if i not in _acc: _acc[i]={s:t for s,t in zip(R['acc_s'][R['acc_off'][i]:R['acc_off'][i+1]],R['acc_t'][R['acc_off'][i]:R['acc_off'][i+1]])}
    return u in _acc[i]
d=np.hypot(c.x-DX,c.y-DY)/1000; c['d_km']=d
rng=np.random.default_rng(1); pick=[]
for lo,hi,k in [(0,2,2),(2,5,3),(5,10,3),(10,18,2),(18,25,2)]:
    ix=c[(c.d_km>lo)&(c.d_km<=hi)&c.tt_median_min.notna()].index; pick+=list(rng.choice(ix,k,replace=False))
rows=[]
for i in pick:
    tts=[]
    for t0 in R['deps']:
        b=forward(i,int(t0)); tts.append(min(b-t0 if b<INF else np.inf, R['walk_only'][i]))
    fw=np.median(np.array(tts))/60; pr=c.tt_median_min[i]
    rows.append((i,round(c.d_km[i],1),round(pr,1),round(fw,1),round(abs(pr-fw),1),round(c.walk_only_min[i],0)))
r=pd.DataFrame(rows,columns=['cell','d_km','profile_min','forward_min','abs_diff','walk_only_min']); print(r.to_string(index=False))
print('max abs diff',r.abs_diff.max(),'| cells with diff>1 min:',int((r.abs_diff>1).sum()),'of',len(r))
