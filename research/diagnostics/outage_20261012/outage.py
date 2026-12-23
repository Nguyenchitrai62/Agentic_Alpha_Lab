"""What did the outage from 2026-10-11 17:21 UTC on do to an unattended account? Real resting paper orders of a runner, real 1m prices, no bot.
old = entries without a stop (code before 2026-12-24); new = the same entries with the attached whole-position stop."""
import json, sys, tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import pandas as pd
ROOT=Path(__file__).resolve().parents[3]; sys.path.insert(0,str(ROOT))
from bot.paper import PaperExchange
from bot import run, mirror
SY=run.SYMS; D=ROOT/"data/raw/majors_1m_oos_20261224"; DEAD=pd.Timestamp("2026-10-11 17:21",tz="UTC")
def resting(tag):
    d=ROOT/f"artifacts/bot/{tag}"; st=json.loads(sorted(d.glob("state.json.bak_20261223T*"))[-1].read_text(encoding="utf8")); o={}
    for l in open(d/"actions.jsonl",encoding="utf8"):
        r=json.loads(l)
        if r["t"]>="2026-12": break
        if r["op"]=="place": o[r["payload"]["orderLinkId"]]=dict(r["payload"])
        elif r["op"] in ("cancel","fill"): o.pop(r["link"],None)
        elif r["op"]=="amend" and r["link"] in o:
            o[r["link"]].update({k:r[k] for k in ("price","qty","triggerPrice") if k in r})
    return {k:v for k,v in o.items() if k in st["links"]}, st
def one(tag):
    o,st=resting(tag); B={s:pd.read_parquet(D/f"{s}_1m_oos.parquet") for s in SY}; inst={s:dict(tick="0.0001") for s in SY}
    want={k:mirror.Order(**st["links"][k]["order"]) for k in o}; sl=run.position_stops(want,{}); res={}
    for name in ("old","new"):
        ex=PaperExchange(None,Path(tempfile.mkdtemp())/"e.json",5000.0,SY)
        for k,p in o.items():
            p=dict(p,t_ms=0)
            if name=="new": p=run.with_position_stop(p,want[k],sl,inst)
            ex.s["orders"][k]=p
        rows=[]; T=[b[(b.open_time>=DEAD)] for b in B.values()]
        M=[list(zip((b.open_time.astype("int64")//10**(9 if False else 0)).tolist(),b.open,b.high,b.low,b.close)) for b in T]
        lo=ex.equity_usdt()
        t0=T[0].open_time.tolist()
        for i,t in enumerate(t0):
            ms=int(t.timestamp()*1000)
            for s,m in zip(SY,M): ex._minute(s,ms,*[float(x) for x in m[i][1:]])
            if i%60==0:
                rows.append((t,ex.equity_usdt(),sum(p["qty"]*ex.s["last_close"][k.split("|")[0]] for k,p in ex.s["pos"].items())))
        q=pd.DataFrame(rows,columns=["t","equity","gross"]).set_index("t"); fills=[e for e in ex.s["execs"] if e["orderLinkId"]]; 
        at=lambda h: round(100*(q.equity.asof(DEAD+pd.Timedelta(hours=h))/5000-1),1)
        res[name]=dict(resting=len(o),filled=len(fills),stops=len(ex.s["execs"])-len(fills),gross_max=round(q.gross.max()/5000,2),pnl_24h=at(24),pnl_7d=at(168),pnl_30d=at(720),end=at(24*80),worst=round(100*(q.equity.min()/5000-1),1),worst_t=str(q.equity.idxmin())[:16])
    return tag,res
if __name__=="__main__":
    out={}
    with ProcessPoolExecutor(3) as p:
        for tag,r in p.map(one,["paper_d17bfg2","paper_d13bf","paper"]):
            out[tag]=r; print(tag); [print("  ",k,v) for k,v in r.items()]
    (Path(__file__).parent/"result.json").write_text(json.dumps(out,indent=1))
