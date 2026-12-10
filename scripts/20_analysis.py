import os, json, yaml, numpy as np, pandas as pd, statsmodels.formula.api as smf
from pyproj import Transformer
from libpysal.weights import KNN
from esda.moran import Moran
import spreg
exec(open('scripts/_cfg.py').read()); rng=np.random.default_rng(42)
DID=os.environ.get('DEST',cfg['destinations'][0]['id']); dest=next(x for x in cfg['destinations'] if x['id']==DID); print('destination',dest['name'])
c=pd.read_pickle(f'{OUT}cells_tt_{DID}.pkl')
t=Transformer.from_crs(4326,3035,always_xy=True); hx,hy=t.transform(cfg['city_centre']['lon'],cfg['city_centre']['lat']); dx,dy=t.transform(dest['lon'],dest['lat'])
c['d_centre_km']=np.hypot(c.x-hx,c.y-hy)/1000; c['d_campus_km']=np.hypot(c.x-dx,c.y-dy)/1000
pop=pd.read_csv('data/raw/zensus_pop/x/Zensus2022_Bevoelkerungszahl_100m-Gitter.csv',sep=';',usecols=['GITTER_ID_100m','Einwohner'])
c=c.merge(pop,on='GITTER_ID_100m',how='left'); c['log_pop']=np.log(c.Einwohner)
c['tt10']=c.tt_median_min/10; c['flag']=(c.werterlaeuternde_Zeichen=='KLAMMERN').astype(int)
c['block']=((c.x//1000).astype(int).astype(str)+'_'+(c.y//1000).astype(int).astype(str))
d=c.dropna(subset=['tt10','rent','d_centre_km','log_pop']).reset_index(drop=True)
print('cells in study area',len(c),'| analysed',len(d),'| dropped (no time or no pop count)',len(c)-len(d))
res={'n_area':int(len(c)),'n_analysed':int(len(d))}
print('corr(tt, d_campus)',d.tt_median_min.corr(d.d_campus_km).round(3),'| corr(tt, d_centre)',d.tt_median_min.corr(d.d_centre_km).round(3),'| corr(d_centre,d_campus)',d.d_centre_km.corr(d.d_campus_km).round(3),'| corr(tt,rent)',d.tt_median_min.corr(d.rent).round(3),'spearman',d.tt_median_min.corr(d.rent,method='spearman').round(3))
forms={'M1 rent~tt':'rent ~ tt10','M2 +dist centre':'rent ~ tt10 + d_centre_km','M3 +dist centre +log pop':'rent ~ tt10 + d_centre_km + log_pop','M4 +flag':'rent ~ tt10 + d_centre_km + log_pop + flag'}
codes=pd.factorize(d.block)[0]
out={}
for k,f in forms.items():
    m=smf.ols(f,d).fit(cov_type='cluster',cov_kwds={'groups':codes}); b=m.params['tt10']; ci=m.conf_int().loc['tt10'].values
    out[k]=dict(beta_per_10min=b,ci_lo=ci[0],ci_hi=ci[1],p=m.pvalues['tt10'],r2=m.rsquared,n=int(m.nobs)); print(k,{a:round(float(v),3) for a,v in out[k].items()})
res['ols']=out
# block bootstrap on M3
blocks=d.block.unique(); grp={b:g.index.values for b,g in d.groupby('block')}; bs=[]
for _ in range(500):
    pick=rng.choice(blocks,len(blocks)); idx=np.concatenate([grp[b] for b in pick]); bs.append(smf.ols(forms['M3 +dist centre +log pop'],d.loc[idx]).fit().params['tt10'])
res['boot_M3']=dict(lo=float(np.percentile(bs,2.5)),hi=float(np.percentile(bs,97.5)),n=500); print('block bootstrap M3 95% CI',np.round(np.percentile(bs,[2.5,97.5]),3))
# robustness: exclude flagged, exclude <=1km, Spearman-ish log rent
for name,sub,f in [('exclude KLAMMERN',d[d.flag==0],forms['M3 +dist centre +log pop']),('log rent (% per 10 min)',d.assign(rent=np.log(d.rent)),forms['M3 +dist centre +log pop']),('only >2 km from campus',d[d.d_campus_km>2],forms['M3 +dist centre +log pop']),('within 12 km',d[d.d_campus_km<=12],forms['M3 +dist centre +log pop'])]:
    m=smf.ols(f,sub).fit(cov_type='cluster',cov_kwds={'groups':pd.factorize(sub.block)[0]}); ci=m.conf_int().loc['tt10']; res.setdefault('robust',{})[name]=dict(beta=float(m.params['tt10']),lo=float(ci[0]),hi=float(ci[1]),n=int(m.nobs)); print(name,round(m.params['tt10'],3),ci.round(3).tolist(),int(m.nobs))
# spatial autocorrelation
w=KNN.from_array(np.c_[d.x,d.y],k=8); w.transform='r'
m3=smf.ols(forms['M3 +dist centre +log pop'],d).fit()
for nm,v in [('rent',d.rent.values),('tt',d.tt_median_min.values),('OLS M3 residuals',m3.resid.values)]:
    mi=Moran(v,w,permutations=499); res.setdefault('moran',{})[nm]=dict(I=float(mi.I),p_sim=float(mi.p_sim)); print('Moran I',nm,round(mi.I,3),'p_sim',mi.p_sim)
X=d[['tt10','d_centre_km','log_pop']].values; y=d[['rent']].values
try:
    e=spreg.ML_Error(y,X,w=w,name_x=['tt10','d_centre_km','log_pop'],method='LU'); sp={'model':'ML spatial error (kNN8)','beta_tt10':float(e.betas[1][0]),'se':float(e.std_err[1]),'lambda':float(e.betas[-1][0])}
    sp['lo']=sp['beta_tt10']-1.96*sp['se']; sp['hi']=sp['beta_tt10']+1.96*sp['se']
    l=spreg.ML_Lag(y,X,w=w,method='LU'); sp['lag_beta_tt10']=float(l.betas[1][0]); sp['lag_rho']=float(l.rho); sp['lag_se']=float(l.std_err[1])
    res['spatial']=sp; print(sp)
except Exception as ex: print('spatial model failed',repr(ex))
# binned medians
d['bin']=pd.cut(d.tt_median_min,[0,15,30,45,60,90,120,300]); bt=d.groupby('bin',observed=True).agg(n=('rent','size'),median=('rent','median'),q25=('rent',lambda s:s.quantile(.25)),q75=('rent',lambda s:s.quantile(.75))).round(2); print(bt)
res['bins']=[dict(bin=str(i),**r) for i,r in bt.reset_index().set_index('bin').iterrows()] if False else json.loads(bt.reset_index().assign(bin=lambda t:t.bin.astype(str)).to_json(orient='records'))
json.dump(res,open(f'{OUT}results_{DID}.json','w'),indent=1,default=float); d.to_pickle(f'{OUT}analysis_cells_{DID}.pkl')
