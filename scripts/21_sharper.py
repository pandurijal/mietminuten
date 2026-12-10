exec(open('scripts/_cfg.py').read())
import os, numpy as np, pandas as pd, geopandas as gpd, statsmodels.formula.api as smf
d=pd.read_pickle(f"{OUT}analysis_cells_{os.environ.get('DEST',cfg['destinations'][0]['id'])}.pkl")
g=gpd.read_file('data/raw/zensus_grid/x/EPSG_25832/VG250_GEM.shp')[['GEN','geometry']]
pts=gpd.GeoDataFrame(d[['GITTER_ID_100m']],geometry=gpd.points_from_xy(d.x,d.y),crs=3035).to_crs(g.crs)
d['gem']=gpd.sjoin(pts,g,how='left',predicate='within').GEN.values
d['dc10']=d.d_campus_km; d['dz']=d.d_centre_km
def fit(f,sub,label):
    m=smf.ols(f,sub).fit(cov_type='cluster',cov_kwds={'groups':pd.factorize(sub.block)[0]}); ci=m.conf_int().loc['tt10']
    print(f'{label:55s} beta/10min={m.params["tt10"]:+.3f} [{ci[0]:+.3f},{ci[1]:+.3f}] n={int(m.nobs)} R2={m.rsquared:.2f}'); return m
print('municipalities:',d.gem.nunique(),'| missing gem:',int(d.gem.isna().sum()))
fit('rent ~ tt10 + d_centre_km + log_pop',d,'M3 (reference)')
fit('rent ~ tt10 + d_campus_km + d_centre_km + log_pop',d,'+ distance to campus held fixed')
fit('rent ~ tt10 + I(d_campus_km**2)+d_campus_km + d_centre_km + log_pop',d,'+ campus distance (quadratic)')
# excess time: transit time vs what distance predicts (accessibility, not remoteness)
base=smf.ols('tt_median_min ~ d_campus_km + I(d_campus_km**2)',d).fit(); d['excess10']=base.resid/10
m=smf.ols('rent ~ excess10 + d_campus_km + I(d_campus_km**2)+ d_centre_km + log_pop',d).fit(cov_type='cluster',cov_kwds={'groups':pd.factorize(d.block)[0]})
ci=m.conf_int().loc['excess10']; print(f'{"rent ~ excess time (vs. distance-predicted) +controls":55s} beta/10min={m.params["excess10"]:+.3f} [{ci[0]:+.3f},{ci[1]:+.3f}]  (excess sd={d.excess10.std()*10:.1f} min)')
# within-municipality
big=d.gem.value_counts(); keep=big[big>=30].index; s=d[d.gem.isin(keep)]
fit('rent ~ tt10 + C(gem) + log_pop',s,f'municipality FE ({len(keep)} municipalities, >=30 cells)')
fit('rent ~ tt10 + C(gem) + d_centre_km + log_pop',s,'municipality FE + dist centre')
kl=d[d.gem=='Kaiserslautern']; fit('rent ~ tt10 + d_centre_km + log_pop',kl,'Kaiserslautern city only')
print('KL cells',len(kl),'| tt sd within KL (min)',round(kl.tt_median_min.std(),1),'| corr tt~d_centre in KL',round(kl.tt_median_min.corr(kl.d_centre_km),2))
