import osmium, yaml, numpy as np, pickle
from pyproj import Transformer
exec(open('scripts/_cfg.py').read())
t=Transformer.from_crs(4326,3035,always_xy=True)
dx,dy=t.transform(cfg['destinations'][0]['lon'],cfg['destinations'][0]['lat']); R=(cfg['study_area']['radius_km']+3)*1000
NO={'motorway','motorway_link','trunk','trunk_link','raceway','bridleway','construction','proposed','corridor','elevator'}
class H(osmium.SimpleHandler):
    def __init__(s): super().__init__(); s.ways=[]; s.used=set()
    def way(s,w):
        hw=w.tags.get('highway')
        if not hw or hw in NO: return
        if w.tags.get('foot')=='no' or w.tags.get('access') in('private','no') and w.tags.get('foot') not in('yes','designated','permissive'): return
        ids=[n.ref for n in w.nodes]
        if len(ids)<2: return
        s.ways.append(ids); s.used.update(ids)
h=H(); h.apply_file(cfg['osm_pbf'])   # pass 1: ways (nodes not located yet)
print('ways',len(h.ways),'node refs',len(h.used))
class N(osmium.SimpleHandler):
    def __init__(s,used): super().__init__(); s.u=used; s.c={}
    def node(s,n):
        if n.id in s.u and n.location.valid(): s.c[n.id]=(n.location.lon,n.location.lat)
n=N(h.used); n.apply_file(cfg['osm_pbf'])
ids=np.array(list(n.c)); ll=np.array([n.c[i] for i in ids]); x,y=t.transform(ll[:,0],ll[:,1]); keep=np.hypot(x-dx,y-dy)<=R
ids,x,y=ids[keep],x[keep],y[keep]; idx={int(i):k for k,i in enumerate(ids)}
a=[];b=[]
for w in h.ways:
    for p,q in zip(w[:-1],w[1:]):
        if p in idx and q in idx: a.append(idx[p]); b.append(idx[q])
a=np.array(a);b=np.array(b); L=np.hypot(x[a]-x[b],y[a]-y[b])
pickle.dump(dict(x=x,y=y,a=a,b=b,L=L),open(OUT+'walk_graph.pkl','wb'))
print('nodes',len(x),'edges',len(a),'total km',round(L.sum()/1000))
