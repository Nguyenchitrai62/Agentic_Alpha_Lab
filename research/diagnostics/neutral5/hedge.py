import pickle, importlib.util, numpy as np, pandas as pd
from pathlib import Path
R=Path(__file__).resolve().parents[3]; s=importlib.util.spec_from_file_location("pod",R/"research/diagnostics/phase_offset_dips/phase_offset_dips.py"); pod=importlib.util.module_from_spec(s); s.loader.exec_module(pod)
runs=pickle.loads((R/"research/diagnostics/align4p/align4p_runs.pkl").read_bytes()); M=pod.minutes(); b=M["BTCUSDT"]["close"]; L=[]
for sh in range(4):
    e=pd.DataFrame(runs[sh]["G2"]["events"]); e["t"]=pd.to_datetime(e.t,utc=True); k=e.index[e.kind=="rung_fill"]; f=e.loc[k].reset_index(drop=True); x=e.loc[k+1].reset_index(drop=True)
    assert (x.symbol==f.symbol).all() and (x.kind!="rung_fill").all(); f["ret"],f["tx"],f["sh"]=x.ret.astype(float),x.t,sh; L.append(f)
f=pd.concat(L,ignore_index=True); f=f[(f.t>=pd.Timestamp("2021-09-24",tz="UTC"))&(f.t<pd.Timestamp("2025-09-24",tz="UTC"))].reset_index(drop=True); assert (f.tx>=f.t).all()
H4={c:np.log(M[c]["close"].resample("4h").last()).diff() for c in M}; beta={c:(H4[c].rolling(360,min_periods=200).cov(H4["BTCUSDT"])/H4["BTCUSDT"].rolling(360,min_periods=200).var()).shift(1) for c in M if c!="BTCUSDT"}
mv=b.reindex(f.tx.dt.floor("min"),method="ffill").to_numpy()/b.reindex(f.t.dt.floor("min"),method="ffill").to_numpy()-1; alt=(f.symbol!="BTCUSDT").to_numpy()
be=np.ones(len(f))
for c in beta: i=f.symbol==c; be[i]=beta[c].reindex(f.t[i].dt.floor("4h"),method="ffill").to_numpy()
rows={"none":f.ret.to_numpy(),"H1":np.where(alt,f.ret-mv-.0011,f.ret),"H2":np.where(alt,f.ret-be*mv-.0011*be,f.ret)}
print("fills",len(f),"alts",alt.mean().round(2),"hold h median",round(((f.tx-f.t).dt.total_seconds()/3600).median(),1),"BTC move while held, bps mean",round(1e4*mv[alt].mean(),1),"beta median",np.nanmedian(be[alt]).round(2))
for n,r in rows.items():
    d=(pd.Series(r*f.weight.to_numpy()/4,index=f.tx)).resample("1D").sum(); c=d.cumsum(); y=[100*d[(d.index>=pd.Timestamp(f"{q}-09-24",tz="UTC"))&(d.index<pd.Timestamp(f"{q+1}-09-24",tz="UTC"))].sum() for q in range(2021,2025)]
    print(n,"sum %",round(100*d.sum(),1),"by year",np.round(y,1),"maxDD of sum",round(100*(c.cummax()-c).max(),1),"t",round(d.mean()/d.std()*len(d)**.5,2),"mean bps",round(1e4*np.nanmean(r),1),"win",round(100*np.nanmean(r>0)))
