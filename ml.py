import numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
from sklearn.ensemble import RandomForestRegressor
from sklearn.svm import SVR
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.model_selection import LeaveOneOut, cross_val_predict
D=pd.read_pickle('D.pkl'); D['N']=D.N.astype(float); yv=np.log10(D.N.values)
def r2(y,yh): return 1-((y-yh)**2).sum()/((y-y.mean())**2).sum()
loo=LeaveOneOut(); res={}
base=np.array([yv[np.arange(20)!=i].mean() for i in range(20)]); res['Mean-only baseline']=(r2(yv,base),np.sqrt(((yv-base)**2).mean()))
def run(nm,X):
    rf=RandomForestRegressor(300,random_state=42,n_jobs=-1); yh=cross_val_predict(rf,X,yv,cv=loo)
    sv=make_pipeline(StandardScaler(),SVR(kernel='rbf',C=10,epsilon=0.05,gamma=1.0)); yh2=cross_val_predict(sv,X,yv,cv=loo)
    res['RFR | '+nm]=(r2(yv,yh),np.sqrt(((yv-yh)**2).mean())); res['SVR | '+nm]=(r2(yv,yh2),np.sqrt(((yv-yh2)**2).mean()))
    return yh,yh2
oh=pd.get_dummies(D.Pattern).values.astype(float)
run('One-hot pattern + bed temp (original feature set)',np.c_[D.Bed.values,oh])
run('Stress only',D[['S']].values.astype(float))
run('Bed temp only (batch proxy)',D[['Bed']].values.astype(float))
yhRF,yhSV=run('Stress + bed temp + filament use',D[['S','Bed','Fil_g']].values.astype(float))
for k,v in res.items(): print(f'{k:62s} R2={v[0]:6.3f}  RMSE={v[1]:.3f}')
np.save('yhRF.npy',yhRF); np.save('yhSV.npy',yhSV); pd.to_pickle(res,'mlres.pkl')
# importance for the stress+bed+filament RF (permutation on LOO predictions)
X=D[['S','Bed','Fil_g']].values.astype(float); rng=np.random.default_rng(3); base_err=((yv-yhRF)**2).mean(); imp=[]
for j in range(3):
    ds=[]
    for rep in range(8):
        Xp=X.copy(); Xp[:,j]=rng.permutation(Xp[:,j])
        yp=cross_val_predict(RandomForestRegressor(60,random_state=rep,n_jobs=-1),Xp,yv,cv=loo); ds.append(((yv-yp)**2).mean()-base_err)
    imp.append(np.mean(ds))
print('perm-importance dMSE [stress,bed,filament]:',np.round(imp,4)); np.save('imp.npy',np.array(imp))
