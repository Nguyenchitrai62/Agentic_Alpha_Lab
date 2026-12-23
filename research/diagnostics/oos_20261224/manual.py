"""Test 3 of PLAN.md: the app's MANUAL pipelines on 2026-10-09 .. 2026-12-23. Runs scripts/forward_trade.py itself; only the clock, the kline source (local
1m archive) and the output folder are replaced, so nothing the app reads is touched.  manual.py <candidate,...>"""
try:
    import torch  # noqa: F401
except ImportError:  # a server without torch: only the DLL load order on the research PC needs it
    pass
import importlib.util, json, sys
from datetime import datetime
from pathlib import Path
import numpy as np, pandas as pd
ROOT=Path(__file__).resolve().parents[3]; HERE=Path(__file__).parent; sys.path.insert(0,str(ROOT/"src"))
def load(n,p):
    s=importlib.util.spec_from_file_location(n,str(p)); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
S,END=pd.Timestamp("2026-10-09",tz="UTC"),pd.Timestamp("2026-12-22 23:59:30",tz="UTC")
so=load("score_oos",ROOT/"research/diagnostics/oc_bookoos/score_oos.py"); so.OOS_DIR,so.OOS_START,so.WARM_DAYS=ROOT/"data/raw/majors_1m_oos_20261224",S,230
M={s:v[v.index<END.floor("min")] for s,v in so.load_minutes(END).items()}
O4={s:v.groupby(v.index.floor("4h"))[["open","high","low","close"]].agg(dict(open="first",high="max",low="min",close="last")) for s,v in M.items()}
def fetch(sym,iv,a,b=None,session=None,cache_dir=None):
    d=M[sym] if iv=="1m" else O4[sym]; step=pd.Timedelta("1min") if iv=="1m" else pd.Timedelta("4h")
    a,b=pd.Timestamp(a),pd.Timestamp(b); d=d[(d.index>=a)&(d.index+step<=b)]; return d.rename_axis("open_time").reset_index()
import agentic_alpha_lab.data.binance_usdm as bu
bu.fetch_klines=bu.fetch_klines_cached=fetch
class Clock(datetime):
    @classmethod
    def now(cls,tz=None): return END.to_pydatetime()
res={}; f=HERE/"results_manual.json"
if f.exists(): res=json.loads(f.read_text())
for cand in sys.argv[1].split(","):
    ft=load("ft_"+cand,ROOT/"scripts/forward_trade.py"); ft.datetime=Clock; out=HERE/"manual_plans"; out.mkdir(exist_ok=True); ft.OUT=out/"trade_plan.json"; cap={}; base=ft._load
    def _load(n,p,cap=cap,base=base):
        m=base(n,p)
        if n=="engine_user_tm":
            sim=m.simulate
            def simulate(*a,**k):
                inner=m.summarize
                def spy(idx,net,eq,eq_min,g,stats,eq_max=None): cap.update(eq=eq.copy(),mn=eq_min.copy(),idx=idx); return inner(idx,net,eq,eq_min,g,stats,eq_max)
                m.summarize=spy; cap["ev"]=k["events"]; return sim(*a,**k)
            m.simulate=simulate
        return m
    ft._load=_load; sys.argv=["forward_trade.py","--candidate",cand,"--from","2026-10-09"]; a=ft.main()
    lv=np.asarray(cap["idx"]>=S-pd.Timedelta(hours=4)); eq,mn=cap["eq"][lv],cap["mn"][lv]; pk=np.maximum.accumulate(np.concatenate([[1.0],eq]))[:-1]
    ev=[e for e in cap["ev"] if pd.Timestamp(e["t"])>=S]; r=[e["ret"] for e in ev if e["kind"] in("rung_tp","rung_sl","rung_timeout") and "ret" in e]; b=[x for _,x in so.book_episodes(ev)]
    w=lambda z: round(100*float(np.mean(np.array(z)>0)),1) if z else None
    res[cand]=dict(total=round(100*(eq[-1]-1),2),monthly=round(100*(eq[-1]**(365/12/75)-1),2),dd=round(100*float(np.max(1-np.minimum(mn,eq)/np.maximum(pk,eq*0+pk))),2),dips=len(r),dip_win=w(r),book=len(b),book_win=w(b),all_win=w(r+b)); print(cand,res[cand],flush=True)
f.write_text(json.dumps(res,indent=1))
