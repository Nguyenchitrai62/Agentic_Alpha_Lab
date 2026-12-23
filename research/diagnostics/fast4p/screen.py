"""Do dip fills after a FAST drop pay more than fills after a slow drift? G2 fills of the 5y engine run, selection years only (2021-09-24 .. 2025-09-23).
speed d = (close two minutes before the fill - bid) / (bid x sigma): how far above the bid, in 4h sigmas, the price still was."""
import pickle, sys, importlib.util, numpy as np, pandas as pd
from pathlib import Path
R=Path(__file__).resolve().parents[3]
s=importlib.util.spec_from_file_location("pod",R/"research/diagnostics/phase_offset_dips/phase_offset_dips.py"); pod=importlib.util.module_from_spec(s); s.loader.exec_module(pod)
runs=pickle.loads((R/"research/diagnostics/align4p/align4p_runs.pkl").read_bytes()); M=pod.minutes(); L=[]
for sh in range(4):
    e=pd.DataFrame(runs[sh]["G2"]["events"]); e["t"]=pd.to_datetime(e.t,utc=True); rows=[]
    f=e[e.kind=="rung_fill"].reset_index(drop=True); x=e[e.kind.str.startswith("rung")&(e.kind!="rung_fill")].reset_index(drop=True)
    # the engine appends fill and exit of a rung together
    k=e.index[e.kind=="rung_fill"]; ex=e.loc[k+1].reset_index(drop=True); assert (ex.symbol==f.symbol).all() and ex.kind.str.startswith("rung").all()
    f["ret"]=ex.ret.to_numpy(float); f["exit"]=ex.kind.to_numpy(); f["sh"]=sh; L.append(f)
f=pd.concat(L,ignore_index=True)
f["bar"]=(f.t-pd.to_timedelta(f.sh,unit="h")).dt.floor("4h")+pd.to_timedelta(f.sh,unit="h")
f["m"]=((f.t-f.bar).dt.total_seconds()//60).astype(int)
for c,g in f.groupby("symbol"):
    o=M[c]["open"]; cl=M[c]["close"]
    op=o.reindex(g.bar).to_numpy(); f.loc[g.index,"open"]=op
    for lag in (2,5,15,60): f.loc[g.index,f"c{lag}"]=cl.reindex(g.t-pd.Timedelta(minutes=lag)).to_numpy()
f["sig"]=(1-f.price/f.open)/f.rung
for lag in (2,5,15,60):
    f[f"d{lag}"]=(np.where(f.m>=lag,f[f"c{lag}"],f.open)-f.price)/(f.price*f.sig)   # before the bar open: use the bar open
f["yr"]=((f.t-pd.Timestamp("2021-09-24",tz="UTC")).dt.days//365); f.to_parquet(Path(__file__).parent/"fills.parquet")
def tday(g):
    d=g.groupby(g.t.dt.floor("D")).ret.agg(["sum","count"]); n=d["count"].sum(); m=d["sum"].sum()/n; u=d["sum"]-m*d["count"]; return round(m*1e4,1),round(m/np.sqrt((u**2).sum())*n,2)
d=f[f.yr<4]
print(len(f),len(d),"sigma check",d.sig.describe()[["min","50%","max"]].round(4).to_dict())
for lag in (2,5,15,60):
    q=pd.cut(d[f"d{lag}"],[-9,.25,.5,1,1.5,2.5,99]); print("lag",lag)
    for b,g in d.groupby(q,observed=True):
        print(f"  {str(b):14s} n {len(g):5d} mean,t {tday(g)} win {100*(g.ret>0).mean():.0f} pnl% {100*(g.ret*g.weight).sum()/4:7.1f} by year",[tday(h)[0] for _,h in g.groupby("yr")])
