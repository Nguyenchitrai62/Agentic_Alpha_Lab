"""What should one realistically expect? 5y walk-forward + the replayed Oct-Dec 2026 window, block bootstrap, and a selection haircut."""
import json, pickle, numpy as np, pandas as pd
from pathlib import Path
H=Path(__file__).resolve().parent; runs=pickle.loads((H.parent/"align4p/align4p_runs.pkl").read_bytes()); rng=np.random.default_rng(0)
def d5(r): return pd.concat([pd.Series(runs[s][r]["eq"],index=pd.to_datetime(runs[s][r]["t"],utc=True)).resample("1D").last().ffill().pct_change().fillna(0) for s in range(4)],axis=1).mean(axis=1)
def oos(r):
    f=pd.read_parquet(H/f"eq_{r}.parquet"); return f
out={}
for r in ("G2","BOOK","DIP"):
    x=d5(r); lx=np.log1p(x)
    sr=lx.mean()/lx.std()*np.sqrt(365)
    try:
        e=oos("run_2026-10-09_"+r); c=e.select_dtypes("number"); o=c.resample("1D").last().ffill().pct_change().fillna(0).mean(axis=1)
    except Exception as ex: o=None; print(r,"oos",repr(ex)[:200])
    row=dict(daily_n=len(x),sharpe5y=round(sr,2),t5y=round(lx.mean()/lx.std()*np.sqrt(len(lx)),2),mo5y=round(100*(np.exp(lx.mean()*30.4)-1),2))
    if o is not None:
        a=np.concatenate([lx,np.log1p(o)]); row["mo_5y+oos"]=round(100*(np.exp(a.mean()*30.4)-1),2)
    # best-of-N haircut: expected max Sharpe of N independent null strategies over T years
    T=len(x)/365
    for N in (50,330):
        z=np.sqrt(2*np.log(N)); emax=(z-(np.log(np.log(N))+np.log(4*np.pi))/(2*z))/np.sqrt(T); row[f"null_max_SR_N{N}"]=round(emax,2)
    for hc in (1.0,0.5):
        y=lx.to_numpy()-lx.mean()*(1-hc); L=20; n=365; st=rng.integers(0,len(y)-L,(4000,n//L+1))
        p=np.stack([y[(st+k)] for k in range(L)],axis=2).reshape(4000,-1)[:,:n]; c=np.cumsum(p,1); dd=1-np.exp(c-np.maximum.accumulate(np.maximum(c,0),1))
        row[f"1y_keep{int(hc*100)}%"]=dict(median_mo=round(100*(np.exp(np.median(c[:,-1])/12)-1),2),P_loss=round((c[:,-1]<0).mean(),3),P_DD20=round((dd.max(1)>.2).mean(),3),P_ge5mo=round((c[:,-1]>12*np.log(1.05)).mean(),3))
    out[r]=row; print(r,json.dumps(row,indent=0).replace("\n"," "))
(H/"results_expect.json").write_text(json.dumps(out,indent=1))
