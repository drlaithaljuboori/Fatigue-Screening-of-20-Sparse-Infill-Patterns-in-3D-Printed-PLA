import numpy as np, pandas as pd
def km(t,event):
    t=np.asarray(t,float); e=np.asarray(event,int)
    order=np.argsort(t); t=t[order]; e=e[order]
    ut=np.unique(t[e==1]); S=1.0; ts=[0.0]; ss=[1.0]
    for u in ut:
        n=(t>=u).sum(); d=((t==u)&(e==1)).sum()
        S*=1-d/n; ts.append(u); ss.append(S)
    return np.array(ts),np.array(ss)
def quant(ts,ss,p):
    """MATLAB-style interp1(S,t,p,'linear','extrap')"""
    # S decreasing; use np.interp on reversed
    if p>=ss.min():
        return np.interp(p,ss[::-1],ts[::-1])   # ss may contain ties; fine here
    # extrapolate with last two points
    x=ss[-2:];y=ts[-2:]
    return y[0]+(p-x[0])*(y[1]-y[0])/(x[1]-x[0])
def km_first_below(ts,ss,p):
    """step-function (strict KM) quantile: first time S<=p"""
    idx=np.where(ss<=p)[0]
    return ts[idx[0]] if len(idx) else np.nan
