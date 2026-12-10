import sys, yaml, numpy as np, pandas as pd, geopandas as gpd
from pyproj import Transformer
R='data/raw/'; exec(open('scripts/_cfg.py').read())
tr=Transformer.from_crs(4326,3035,always_xy=True)
dx,dy=tr.transform(cfg['destinations'][0]['lon'],cfg['destinations'][0]['lat'])
rad=cfg['study_area']['radius_km']*1000
print('destination EPSG:3035',round(dx),round(dy))
for res,f in [('100m','100m'),('1km','1km')]:
    df=pd.read_csv(f'{R}zensus_rent/x/Zensus2022_Durchschn_Nettokaltmiete_{f}-Gitter.csv',sep=';',dtype=str,keep_default_na=False)
    print('\n=====',res,'national rows',len(df),'cols',list(df.columns))
    xc,yc=[c for c in df.columns if c.startswith('x_mp')][0],[c for c in df.columns if c.startswith('y_mp')][0]
    vc=[c for c in df.columns if c.startswith('durchsch')][0]; fc='werterlaeuternde_Zeichen'
    df['x']=df[xc].astype(float); df['y']=df[yc].astype(float)
    print('dup IDs',df.iloc[:,0].duplicated().sum(),'| value-col nonnumeric tokens:',df.loc[~df[vc].str.match(r'^\d+(,\d+)?$'),vc].value_counts().to_dict(),'| flag values:',df[fc].value_counts().to_dict())
    d=np.hypot(df.x-dx,df.y-dy); a=df[d<=rad].copy()
    a['rent']=pd.to_numeric(a[vc].str.replace(',','.'),errors='coerce')
    step=100 if res=='100m' else 1000
    # grid-complete count: cell centres inside the radius
    n=int(rad//step)+2; xs=np.arange(-n,n+1)*step; X,Y=np.meshgrid(xs,xs)
    # align to actual lattice via offset of data
    ox=(df.x.iloc[0]-dx)%step; oy=(df.y.iloc[0]-dy)%step
    tot=int((np.hypot(X+ox+0, Y+oy+0)<=rad).sum())  # approx lattice count
    print(f'cells in file within {cfg["study_area"]["radius_km"]} km: {len(a)} | lattice cells in circle ~{tot} | absent ~{tot-len(a)} ({(tot-len(a))/tot:.1%})')
    print('flags in area:',a[fc].value_counts().to_dict(),'| NaN rent:',int(a.rent.isna().sum()))
    print(a.rent.describe(percentiles=[.05,.25,.5,.75,.95]).round(2).to_dict())
    print('rent<=0:',int((a.rent<=0).sum()),' rent>30:',int((a.rent>30).sum()))
    if res=='100m':
        a['dist_dest_km']=np.hypot(a.x-dx,a.y-dy)/1000
        print(a.groupby(pd.cut(a.dist_dest_km,[0,2,5,10,15,25]),observed=True).agg(cells=('rent','size'),median_rent=('rent','median'),flagged=(fc,lambda s:(s!='').sum())).round(2))
        a.to_pickle(OUT+'rent_area_100m.pkl')
# admin context
g=gpd.read_file(R+'zensus_grid/x/EPSG_25832/VG250_GEM.shp')
pt=gpd.GeoSeries.from_xy([cfg['destinations'][0]['lon']],[cfg['destinations'][0]['lat']],crs=4326).to_crs(g.crs)
print('\nCRS shapefile',g.crs.to_epsg(),'| municipality at destination:',g[g.contains(pt.iloc[0])][['GEN','AGS']].values.tolist())
