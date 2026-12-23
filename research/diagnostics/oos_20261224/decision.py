"""Decision table for the new paper run of G2 (starts 2026-12-24): what do N weeks of results say about the edge? 20-day block bootstrap; keep = share of the edge that is real."""
import json, pickle, numpy as np, pandas as pd
from pathlib import Path
H=Path(__file__).resolve().parent; runs=pickle.loads((H.parent/"align4p/align4p_runs.pkl").read_bytes()); rng=np.random.default_rng(11)
a=pd.concat([pd.Series(runs[s]["G2"]["eq"],index=pd.to_datetime(runs[s]["G2"]["t"],utc=True)).resample("1D").last().ffill().pct_change().fillna(0) for s in range(4)],axis=1).mean(axis=1)
b=pd.read_parquet(H/"eq_run_2026-10-09_G2.parquet")["eq"].resample("1D").last().ffill().pct_change().fillna(0); x=np.concatenate([a,b]); L,B=20,20000; res={}
for w in (8,13,26):
    N=7*w; st=rng.integers(0,len(x)-L,(B,N//L+1)); P=x[(st[:,:,None]+np.arange(L)).reshape(B,-1)[:,:N]]; T={}
    for k in (1.,.5,0.):
        c=np.cumsum(np.log1p(P-x.mean()*(1-k)),1); T[k]=(100*np.expm1(c[:,-1]),100*(1-np.exp((c-np.maximum(np.maximum.accumulate(c,1),0)).min(1))))
    stop=np.quantile(T[1.][0],.05); go=np.quantile(T[0.][0],.80); f=lambda k,t,up: round(100*float(((T[k][0]>=t) if up else (T[k][0]<=t)).mean()))
    res[w]=dict(stop_below=round(float(stop),1),go_above=round(float(go),1),**{f"keep{int(100*k)}":dict(median=round(float(np.median(T[k][0])),1),P_stop=f(k,stop,False),P_go=f(k,go,True),dd95=round(float(np.quantile(T[k][1],.95)),1)) for k in T}); print(w,"weeks",json.dumps(res[w]))
(H/"results_decision.json").write_text(json.dumps(res,indent=1))
