import numpy as np, pandas as pd, time
from scipy import optimize
from km import km, quant
D=pd.read_pickle('D.pkl'); D['ev']=(D.Status!='Run-out').astype(int); D['N']=D.N.astype(float)
def weib_fit(t,ev,x0=None):
    lt=np.log(t); ev=ev.astype(float)
    def nll(p):
        k=np.exp(p[0]); ll_=p[1]
        z=np.exp(k*(lt-ll_))
        return -(ev*(np.log(k)-ll_+(k-1)*(lt-ll_))-z).sum()
    r=optimize.minimize(nll,[0.0,np.log(np.median(t))] if x0 is None else x0,method='BFGS')
    return np.exp(r.x[0]),np.exp(r.x[1]),r.x
def Bp(k,lam,p): return lam*(-np.log(1-p))**(1/k)
sref=9.18; Nt=1e4; rng=np.random.default_rng(42); t0=time.time()
rows=[]
for m in [3,5,10]:
    Ns=D.N.values*(D.S.values/sref)**m
    k,lam,x=weib_fit(Ns,D.ev.values)
    row=dict(m=m,k=k,lam=lam,B10=Bp(k,lam,.10),B5=Bp(k,lam,.05),B1=Bp(k,lam,.01),s90=sref*(Bp(k,lam,.10)/Nt)**(1/m),s95=sref*(Bp(k,lam,.05)/Nt)**(1/m),s99=sref*(Bp(k,lam,.01)/Nt)**(1/m))
    t2,s2=km(Ns,D.ev.values); row['KM_B10']=quant(t2,s2,.9); row['KM_B50']=quant(t2,s2,.5); row['W_B50']=Bp(k,lam,.5)
    bs=[]
    for b in range(1000):
        i=rng.integers(0,20,20); e=D.ev.values[i]
        if e.sum()<4: continue
        try: kk,ll,_=weib_fit(Ns[i],e,x)
        except Exception: continue
        if not (0.2<kk<15): continue
        bs.append([kk,Bp(kk,ll,.1),sref*(Bp(kk,ll,.10)/Nt)**(1/m),sref*(Bp(kk,ll,.05)/Nt)**(1/m),sref*(Bp(kk,ll,.01)/Nt)**(1/m)])
    bs=np.array(bs); row['n_boot']=len(bs)
    for j,nm in enumerate(['k','B10','s90','s95','s99']):
        row[nm+'_lo']=np.percentile(bs[:,j],5); row[nm+'_hi']=np.percentile(bs[:,j],95)
    rows.append(row); print(m,time.time()-t0,flush=True)
T=pd.DataFrame(rows); T.to_pickle('Tdesign.pkl')
pd.set_option('display.width',250); print(T.round(3).T)
ts,ss=km(D.N,D.ev); print('raw KM B10 interp',quant(ts,ss,.9),'B50',quant(ts,ss,.5))
