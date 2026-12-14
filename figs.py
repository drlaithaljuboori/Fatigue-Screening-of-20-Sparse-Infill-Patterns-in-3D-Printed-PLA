import numpy as np, pandas as pd, json
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy import optimize
from km import km, quant
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.linewidth':0.8,'axes.spines.top':False,'axes.spines.right':False,'figure.dpi':200,'savefig.dpi':300})
cA,cB='#1f5fa8','#d9741a'
D=pd.read_pickle('D.pkl'); D['ev']=(D.Status!='Run-out').astype(int); D['N']=D.N.astype(float); D['batch']=(D.Bed==55).astype(int)
tp=np.load('tobit_p.npy'); yhRF=np.load('yhRF.npy'); yhSV=np.load('yhSV.npy')
yv=np.log10(D.N.values)
# ---- Fig 4: parity (original feature set, LOO) ----
from sklearn.ensemble import RandomForestRegressor
from sklearn.svm import SVR
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.model_selection import LeaveOneOut, cross_val_predict
oh=pd.get_dummies(D.Pattern).values.astype(float); Xo=np.c_[D.Bed.values,oh]
yh1=cross_val_predict(RandomForestRegressor(300,random_state=42,n_jobs=-1),Xo,yv,cv=LeaveOneOut())
yh2=cross_val_predict(make_pipeline(StandardScaler(),SVR(kernel='rbf',C=10,epsilon=0.05,gamma=1.0)),Xo,yv,cv=LeaveOneOut())
def r2(y,yh): return 1-((y-yh)**2).sum()/((y-y.mean())**2).sum()
fig,ax=plt.subplots(1,2,figsize=(7.2,3.4))
for a,yh,ttl in zip(ax,[yh1,yh2],['(a) Random Forest (leave-one-out)','(b) SVR, RBF kernel (leave-one-out)']):
    for b,c,l in [(0,cA,'60 °C bed'),(1,cB,'55 °C bed')]:
        mk=D.batch.values==b
        a.scatter(yv[mk],yh[mk],s=34,color=c,edgecolor='k',linewidth=.5,label=l,zorder=3)
    a.plot([2,5],[2,5],'k--',lw=.9); a.set_xlim(2,5); a.set_ylim(2,5); a.set_aspect('equal')
    a.set_xlabel('Observed log$_{10}N_f$'); a.set_ylabel('Predicted log$_{10}N_f$'); a.set_title(ttl,fontsize=9)
    a.text(.04,.92,f'R$^2$ = {r2(yv,yh):.2f}\nRMSE = {np.sqrt(((yv-yh)**2).mean()):.2f}',transform=a.transAxes,va='top',fontsize=8.5)
    a.grid(alpha=.25)
ax[0].legend(loc='lower right',fontsize=8,frameon=False)
plt.tight_layout(); plt.savefig('figs/fig4.png'); plt.close()
print('RF R2',r2(yv,yh1),'SVR',r2(yv,yh2))
# ---- Fig 5: LOO R2 by feature set ----
res=pd.read_pickle('mlres.pkl')
labels=['Pattern + bed\n(original set)','Stress only','Bed temp only\n(batch proxy)','Stress + bed +\nfilament use']
keys=['One-hot pattern + bed temp (original feature set)','Stress only','Bed temp only (batch proxy)','Stress + bed temp + filament use']
rf=[res['RFR | '+k][0] for k in keys]; sv=[res['SVR | '+k][0] for k in keys]
x=np.arange(4); w=.36
fig,a=plt.subplots(figsize=(6.4,3.4))
a.bar(x-w/2,rf,w,color='#3b7d4f',edgecolor='k',lw=.5,label='Random Forest'); a.bar(x+w/2,sv,w,color='#8a8a8a',edgecolor='k',lw=.5,label='SVR (RBF)')
a.axhline(res['Mean-only baseline'][0],color='r',ls='--',lw=1,label='Mean-only baseline'); a.axhline(0,color='k',lw=.6)
a.set_xticks(x); a.set_xticklabels(labels,fontsize=8); a.set_ylabel('Leave-one-out R$^2$'); a.set_ylim(-0.8,0.65); a.legend(frameon=False,fontsize=8,loc='upper center',ncol=3); a.grid(axis='y',alpha=.25)
plt.tight_layout(); plt.savefig('figs/fig5.png'); plt.close()
# ---- Fig 6: S-N scatter with censored arrows and fits ----
fig,a=plt.subplots(figsize=(6.4,4.2))
for b,c,l in [(0,cA,'60 °C bed (tested 22 May–4 Jun)'),(1,cB,'55 °C bed (tested 10–13 Jul)')]:
    d=D[D.batch==b]
    f=d[d.ev==1]; r=d[d.ev==0]
    a.scatter(f.S,f.N,s=36,color=c,edgecolor='k',lw=.5,zorder=3,label=l)
    a.scatter(r.S,r.N,s=36,facecolor='white',edgecolor=c,lw=1.4,zorder=3)
    for _,q in r.iterrows(): a.annotate('',xy=(q.S,q.N*1.9),xytext=(q.S,q.N*1.08),arrowprops=dict(arrowstyle='->',color=c,lw=1.2))
    sg=np.linspace(7.5,15.6,50); a.plot(sg,10**(tp[0]+tp[2]*b+tp[1]*np.log10(sg)),color=c,lw=1.2,alpha=.8)
off={'TPMS-FK':(-6,8),'Quarter Cubic':(8,-5),'Lateral Honeycomb':(-92,-3),'Cross 3D':(8,6),'Rectilinear':(6,6),'Triangles':(-12,-16),'Cross-Zag':(6,4),'Zigzag':(-30,8)}
for _,q in D.iterrows():
    if q.Pattern in off:
        nm={'Quarter Cubic':'Quarter cubic','ZigZag':'Zigzag','Lateral Honeycomb':'Lateral honeycomb'}.get(q.Pattern,q.Pattern)
        a.annotate(nm,(q.S,q.N),xytext=off[q.Pattern],textcoords='offset points',fontsize=7)
a.set_yscale('log'); a.set_xlim(7.4,15.8); a.set_ylim(120,4e5)
a.set_xlabel('Maximum bending stress, $\\sigma_{max}$ (MPa)'); a.set_ylabel('Cycles, $N_f$'); a.grid(alpha=.25,which='both')
from matplotlib.lines import Line2D
h,l=a.get_legend_handles_labels(); h.append(Line2D([],[],marker='o',ls='',mfc='white',mec='k',label='Suspended (no fracture)')); 
a.legend(handles=h,frameon=False,fontsize=8,loc='upper right')
plt.tight_layout(); plt.savefig('figs/fig6.png'); plt.close()
# ---- Fig 7: Kaplan-Meier ----
fig,a=plt.subplots(figsize=(6.4,3.9))
def st(t,e,c,ls,lab,lw=2):
    ts,ss=km(t,e); T=np.r_[ts,ts.max()*1.0]; 
    a.step(np.r_[ts,2e5],np.r_[ss,ss[-1]],where='post',color=c,ls=ls,lw=lw,label=lab)
st(D.N,D.ev,'k','-','All 20 specimens (this revision)')
d17=D[~D.Pattern.isin(['Quarter Cubic','Cross 3D','Lateral Honeycomb'])]
ml={'Hilbert':25978,'ZigZag':11807,'Lightning':14051,'Adaptive Cubic':17389,'Line':6890,'Concentric':20710,'Cubic':34106,'Archimedean Chords':28199,'Support cubic':4372,'Cross-Zag':17954,'Lateral Lattice':4711,'TPMS-FK':457,'TPMS-D':8092}
N17=np.array([ml.get(p,n) for p,n in zip(d17.Pattern,d17.N)])
st(N17,d17.ev,'#888888','--','Omitting 3 shortest-lived (n = 17)',1.6)
st(D.N[D.batch==0],D.ev[D.batch==0],cA,'-','60 °C batch only (n = 12)',1.4)
st(D.N[D.batch==1],D.ev[D.batch==1],cB,'-','55 °C batch only (n = 8)',1.4)
a.axhline(.9,color='r',ls=':',lw=1)
a.set_xscale('log'); a.set_xlim(150,2e5); a.set_ylim(0,1.05)
a.set_xlabel('Cycles, $N_f$ (all stress levels pooled)'); a.set_ylabel('Survival probability, S(N)')
a.legend(frameon=False,fontsize=8,loc='lower left'); a.grid(alpha=.25,which='both')
a.plot([283],[.9],'kD',ms=5,zorder=5); a.plot([3197],[.9],'D',color='#777777',ms=5,zorder=5)
a.annotate('B10 = 283 (all 20)',xy=(283,.9),xytext=(650,.69),fontsize=8,va='top',arrowprops=dict(arrowstyle='-',lw=.6))
a.annotate('B10 = 3,197 (n = 17)',xy=(3197,.9),xytext=(1100,.985),fontsize=8,color='#555555',va='bottom',arrowprops=dict(arrowstyle='-',lw=.6,color='#777777'))
plt.tight_layout(); plt.savefig('figs/fig7.png'); plt.close()
print('figs 4-7 done')
# ---- Fig 8: design stress vs Basquin exponent ----
from scipy import optimize
def weib_fit(t,ev,x0=None):
    lt=np.log(t); ev=ev.astype(float)
    def nll(p):
        k=np.exp(p[0]); l=p[1]; z=np.exp(k*(lt-l)); return -(ev*(np.log(k)-l+(k-1)*(lt-l))-z).sum()
    r=optimize.minimize(nll,[0.0,np.log(np.median(t))] if x0 is None else x0,method='BFGS'); return np.exp(r.x[0]),np.exp(r.x[1]),r.x
Bp=lambda k,l,p: l*(-np.log(1-p))**(1/k)
sref=9.18; Nt=1e4; rng=np.random.default_rng(42); ms=np.array([2,3,4,5,6,8,10,12]); rows=[]
for m in ms:
    Ns=D.N.values*(D.S.values/sref)**m; k,l,x=weib_fit(Ns,D.ev.values)
    pt=[sref*(Bp(k,l,p)/Nt)**(1/m) for p in (.10,.05)]
    bs=[]
    for b in range(1000):
        i=rng.integers(0,20,20); e=D.ev.values[i]
        if e.sum()<4: continue
        try: kk,ll,_=weib_fit(Ns[i],e,x)
        except Exception: continue
        if 0.2<kk<15: bs.append([sref*(Bp(kk,ll,p)/Nt)**(1/m) for p in (.10,.05)])
    bs=np.array(bs); rows.append([m]+pt+list(np.percentile(bs,5,axis=0))+list(np.percentile(bs,95,axis=0)))
R=pd.DataFrame(rows,columns=['m','s90','s95','s90lo','s95lo','s90hi','s95hi']); R.to_pickle('Rm.pkl'); print(R.round(2))
fig,a=plt.subplots(figsize=(6.2,3.8))
a.fill_between(R.m,R.s90lo,R.s90hi,color='#3b7d4f',alpha=.18,lw=0); a.plot(R.m,R.s90,'-o',color='#3b7d4f',ms=4,label='90% reliability (B10)')
a.fill_between(R.m,R.s95lo,R.s95hi,color='#8a3b9d',alpha=.15,lw=0); a.plot(R.m,R.s95,'-s',color='#8a3b9d',ms=4,label='95% reliability (B5)')
a.axvspan(-0.5,6.0,color='#999999',alpha=.12,lw=0); a.axvline(3.04,color='k',ls='--',lw=1)
a.text(3.15,8.6,'estimated\n$\\hat m$ = 3.0\n(90% interval\n−0.5 to 6.0)',fontsize=7.5,va='top')
a.axvline(10,color='r',ls=':',lw=1); a.text(9.9,0.6,'$m$ = 10\n(original\nassumption)',fontsize=7.5,color='r',ha='right')
a.set_xlim(2,12); a.set_ylim(0,9.5); a.set_xlabel('Basquin exponent, $m$'); a.set_ylabel('Design stress for $N \\geq 10^4$ cycles (MPa)')
a.legend(frameon=False,fontsize=8,loc='upper left',bbox_to_anchor=(0.0,0.62)); a.grid(alpha=.25)
plt.tight_layout(); plt.savefig('figs/fig8.png'); plt.close()
