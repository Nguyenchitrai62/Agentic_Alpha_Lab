"""Daily panel of the 77 coins from the local 1m archives: close (23:59), price at 00:10, quote volume."""
import glob, sys, pandas as pd, pyarrow.parquet as pq
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
R=Path(__file__).resolve().parents[3]; D=R/"data/raw"; F=defaultdict(list)
for d in ("alts2020_intraday_20260930","alts_intraday_20260926","majors_intraday_20260924"):
    for f in sorted((D/d).glob("*_1m_20*.parquet")): F[f.name.split("_")[0]].append(f)
for f in sorted((D/"btc_intraday_20260924").glob("klines_1m_20*.parquet")): F["BTCUSDT"].append(f)
for f in sorted((D/"alts_1m_oos_20261224").glob("*.parquet")): F[f.stem].append(f)
for f in sorted((D/"majors_1m_oos_20261224").glob("*_1m_oos.parquet")): F[f.name.split("_")[0]].append(f)
def one(f):
    n=pq.read_schema(f).names; c=["open_time","open","close"]+[x for x in ("quote_volume",) if x in n]; t=pq.read_table(f,columns=c).to_pandas(); t["open_time"]=pd.to_datetime(t.open_time,utc=True)
    t=t.sort_values("open_time"); day=t.open_time.dt.floor("D"); g=t.groupby(day); o=pd.DataFrame({"close":g.close.last(),"n":g.size()}); m=t[(t.open_time-day)==pd.Timedelta("10min")]
    o["p10"]=pd.Series(m.open.to_numpy(float),index=m.open_time.dt.floor("D")); o["qv"]=g.quote_volume.sum() if "quote_volume" in t else float("nan"); return o
out=[]
with ThreadPoolExecutor(2) as ex:
    for s in sorted(F):
        d=pd.concat(list(ex.map(one,F[s]))); d=d.groupby(level=0).agg({"close":"last","n":"max","p10":"last","qv":"max"}); d["sym"]=s; out.append(d.rename_axis("day").reset_index()); print(s,len(d),d.index.min().date(),d.index.max().date(),flush=True)
p=pd.concat(out); p.to_parquet(Path(__file__).parent/"panel.parquet"); print(p.sym.nunique(),len(p))
