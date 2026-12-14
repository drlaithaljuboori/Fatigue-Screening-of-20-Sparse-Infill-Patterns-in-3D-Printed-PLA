import numpy as np, pandas as pd, json
from scipy import stats, optimize
D=pd.read_pickle('D.pkl'); D['ev']=(D.Status!='Run-out').astype(int); D['N']=D.N.astype(float)
D['lN']=np.log10(D.N); D['lS']=np.log10(D.S.astype(float)); D['batch']=(D.Bed==55).astype(int)
def nll(p,X,y,ev):
    sd=np.exp(p[-1]); z=(y-X@p[:-1])/sd
    return -np.where(ev==1,stats.norm.logpdf(z)-np.log(sd),stats.norm.logsf(z)).sum()
def fit(X,y,ev,p0=None):
    if p0 is None: p0=np.r_[np.linalg.lstsq(X,y,rcond=None)[0],np.log(.4)]
    return optimize.minimize(nll,p0,args=(X,y,ev),method='BFGS').x
y=D.lN.values; ev=D.ev.values
X2=np.c_[np.ones(20),D.lS,D.batch]; p=fit(X2,y,ev)
print('coef a,slope,batch =',p[:3],' sd=',np.exp(p[3]))
X1=np.c_[np.ones(20),D.lS]; p1=fit(X1,y,ev); print('no-batch model: slope',p1[1],'sd',np.exp(p1[2]))
rng=np.random.default_rng(7); sl=[];bt=[]
for b in range(2000):
    i=rng.integers(0,20,20)
    if ev[i].sum()<5 or D.batch.values[i].std()==0: continue
    try: q=fit(X2[i],y[i],ev[i],p); sl.append(q[1]); bt.append(q[2])
    except Exception: pass
sl=np.array(sl); bt=np.array(bt)
print('n boot',len(sl),'slope pct 5/50/95',np.percentile(sl,[5,50,95]),'m=-slope CI',-np.percentile(sl,[95,50,5]))
print('batch effect pct 5/50/95',np.percentile(bt,[5,50,95]), ' P(m>=10)',(-sl>=10).mean(),' P(slope>=0)',(sl>=0).mean())
# likelihood-ratio test for batch
ll_full=-nll(p,X2,y,ev); Xr=np.c_[np.ones(20),D.lS]; pr=fit(Xr,y,ev); ll_r=-nll(pr,Xr,y,ev)
LR=2*(ll_full-ll_r); print('LR test batch: chi2=',LR,' p=',stats.chi2.sf(LR,1))
# LR test slope=-10 fixed (m=10): profile
def prof(m):
    off=y+m*D.lS.values   # lN + m lS = a + c*batch
    Xo=np.c_[np.ones(20),D.batch]; q=fit(Xo,off,ev); return -nll(q,Xo,off,ev)
LR10=2*(ll_full-prof(10)); print('LR test m=10: chi2',LR10,'p',stats.chi2.sf(LR10,1))
np.save('tobit_p.npy',p)
json.dump(dict(a=float(p[0]),slope=float(p[1]),batch=float(p[2]),sd=float(np.exp(p[3])),m_lo=float(-np.percentile(sl,95)),m_hi=float(-np.percentile(sl,5)),bt_lo=float(np.percentile(bt,5)),bt_hi=float(np.percentile(bt,95)),LRbatch_p=float(stats.chi2.sf(LR,1)),LR10_p=float(stats.chi2.sf(LR10,1))),open('tobit.json','w'))
