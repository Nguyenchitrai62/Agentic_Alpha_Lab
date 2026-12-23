"""How much of the account should run G2? 1-year block bootstrap (20-day blocks) of the 5y walk-forward plus the unseen Oct-Dec 2026 window.
keep = share of the measured edge that is assumed to be real (1.0 = back-test is right, 0.5 = typical decay, 0.25 = pessimistic)."""
import json, pickle, numpy as np, pandas as pd
from pathlib import Path
H=Path(__file__).resolve().parent; runs=pickle.loads((H.parent/"align4p/align4p_runs.pkl").read_bytes()); rng=np.random.default_rng(7)
def daily(r):
    a=pd.concat([pd.Series(runs[s][r]["eq"],index=pd.to_datetime(runs[s][r]["t"],utc=True)).resample("1D").last().ffill().pct_change().fillna(0) for s in range(4)],axis=1).mean(axis=1)
    b=pd.read_parquet(H/f"eq_run_2026-10-09_{r}.parquet")["eq"].resample("1D").last().ffill().pct_change().fillna(0)
    return np.concatenate([a.to_numpy(),b.to_numpy()])
x=daily("G2"); L,N,B=20,365,20000; st=rng.integers(0,len(x)-L,(B,N//L+1)); P=np.concatenate([x[st+k][:,:,None] for k in range(L)],axis=2).reshape(B,-1)[:,:N]
out=[]
for keep in (1.0,0.5,0.25,0.0):
    y=P-x.mean()*(1-keep)
    for f in (0.25,0.5,0.75,1.0):
        c=np.cumsum(np.log1p(f*y),axis=1); dd=1-np.exp((c-np.maximum(np.maximum.accumulate(c,axis=1),0)).min(axis=1)); e=c[:,-1]
        out.append(dict(keep=keep,capital=f,median_month=round(100*(np.exp(np.median(e)/12)-1),2),P_loss_year=round(100*(e<0).mean(),1),P_DD20=round(100*(dd>.2).mean(),1),P_DD15=round(100*(dd>.15).mean(),1),DD_p95=round(100*np.quantile(dd,.95),1)))
d=pd.DataFrame(out); print(d.to_string(index=False)); d.to_json(H/"results_sizing.json",orient="records",indent=1)
