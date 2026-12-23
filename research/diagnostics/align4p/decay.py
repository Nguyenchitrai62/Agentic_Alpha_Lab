"""Quarterly dip-rung net edge (bps, before weighting) and book/dip/G2 returns, 4-clock mean. Diagnostic only."""
import pickle, numpy as np, pandas as pd
from pathlib import Path
H=Path(__file__).resolve().parent
runs=pickle.loads((H/"align4p_runs.pkl").read_bytes())
fr=[]
for s in range(4):
    e=pd.DataFrame(runs[s]["G2"]["events"]); e=e[e.ret.notna() & e.kind.str.startswith("rung")]; e["s"]=s; fr.append(e)
e=pd.concat(fr); e["t"]=pd.to_datetime(e.t,utc=True); e["q"]=e.t.dt.tz_localize(None).dt.to_period("Q"); e["d"]=e.t.dt.floor("D")
def tday(g):  # day-clustered t
    d=g.groupby("d").ret.agg(["sum","count"]); n=d["count"].sum(); m=d["sum"].sum()/n; u=d["sum"]-m*d["count"]
    return m*1e4, m/np.sqrt((u**2).sum())*n if len(d)>1 else np.nan
rows=[]
for q,g in e.groupby("q"):
    m,t=tday(g); w=np.average(g.ret,weights=g.weight)*1e4
    rows.append(dict(q=str(q),n=len(g),mean_bps=round(m,1),t=round(t,2),win=round(100*(g.ret>0).mean(),1),wmean_bps=round(w,1),pnl_pct=round(100*(g.ret*g.weight).sum()/4,2)))
R=pd.DataFrame(rows)
mix={}
for r in ("G2","BOOK","DIP"):
    x=pd.concat([pd.Series(runs[s][r]["eq"],index=pd.to_datetime(runs[s][r]["t"],utc=True)).resample("1D").last().ffill().pct_change().fillna(0) for s in range(4)],axis=1).mean(axis=1)
    mix[r]=((1+x).groupby(x.index.tz_localize(None).to_period("Q")).prod()-1).mul(100).round(2); mix[r].index=mix[r].index.astype(str)
R=R.set_index("q").join(pd.DataFrame(mix),how="outer"); print(R.to_string())
e["y"]=((e.t-pd.Timestamp("2021-09-24",tz="UTC")).dt.days//365)
for y,g in e.groupby("y"): print("yr",2021+y,len(g),[round(v,2) for v in tday(g)])
e.to_parquet(H/"rungs_g2.parquet"); pd.DataFrame(mix).to_csv(H/"quarterly.csv")
