"""Undo the bogus catch-up of 2026-12-23 18:29 UTC in the paper runners (old code filled October bids and closed them at December prices).
State before the outage is rebuilt exactly; the resting entries are dropped, as the dead-man guard now does. Everything is copied first."""
import json, os, shutil, sys
from pathlib import Path
import pandas as pd
R=Path(__file__).resolve().parents[3]; sys.path.insert(0,str(R)); from bot.bybit_v5 import Bybit, MAINNET
BK=R/"artifacts/bot/_outage_20261224"; DEC=int(pd.Timestamp("2026-12-01",tz="UTC").timestamp()*1000); CUT="2026-12-23 18:2"
DEAD=int(pd.Timestamp("2026-10-11 17:21",tz="UTC").timestamp()*1000); now=int(pd.Timestamp.now(tz="UTC").floor("min").timestamp()*1000)
pub=Bybit(base=MAINNET); settle={}
def px(s,t):
    if (s,t) not in settle: settle[s,t]=float(pub.public("/v5/market/kline",category="linear",symbol=s,interval="1",start=t,end=t,limit=1)["list"][0][1])
    return settle[s,t]
SET=[int(pd.Timestamp(x,tz="UTC").timestamp()*1000) for x in ("2026-12-23 08:00","2026-12-23 16:00")]
act="--act" in sys.argv
for d in sorted((R/"artifacts/bot").glob("paper*")):
    if not (d/"exchange.json").exists(): continue
    e=json.loads((d/"exchange.json").read_text()); bak=sorted(d.glob("state.json.bak_20261223T*"))[-1]; b=json.loads(bak.read_text(encoding="utf8"))
    dec=[x for x in e["execs"] if int(x["execTime"])>=DEC]; ords={x["orderLinkId"]:(b["links"].get(x["orderLinkId"]) or {}).get("order") or {} for x in dec}
    ent=[x for x in dec if ords[x["orderLinkId"]].get("kind") in ("entry","add")]; oth=[x for x in dec if x not in ent]
    curve=[c for c in e["equity_curve"] if c[0]<"2026-12"]; lasteq=curve[-1][1]
    fees=sum(float(x["execQty"])*float(x["execPrice"])*0.0002 for x in ent); fund=sum(1e-4*float(x["execQty"])*px(ords[x["orderLinkId"]]["symbol"],t) for x in ent for t in SET if int(x["execTime"])<=t)
    pos=dict(e["pos"]); spot=e.get("spot"); orders={}
    if oth:  # runner "paper": two open book pieces with native exits: replay the outage with the exits only
        led={k:v for k,v in b["ledger"].items() if float(v.get("qty") or 0)>0}; q=sum(v["qty"] for v in led.values()); avg=sum(v["qty"]*v["entry"] for v in led.values())/q
        sym=next(iter(led.values()))["symbol"]; pos={f"{sym}|1":dict(qty=q,avg=avg)}; lc=float(pub.public("/v5/market/kline",category="linear",symbol=sym,interval="1",start=DEAD-22*60000,end=DEAD-21*60000,limit=1)["list"][0][4])
        cash=lasteq-(lc-avg)*q; last=DEAD
        for l in open(d/"actions.jsonl",encoding="utf8"):
            r=json.loads(l)
            if r["t"]>=CUT: break
            if r["op"]=="place" and r["payload"].get("reduceOnly") and (b["links"].get(r["payload"]["orderLinkId"],{}).get("order") or {}).get("piece") in led: orders[r["payload"]["orderLinkId"]]=dict(r["payload"],t_ms=0)
            elif r["op"] in("cancel","fill"): orders.pop(r.get("link"),None)
            elif r["op"]=="amend" and r["link"] in orders: orders[r["link"]].update({k:r[k] for k in ("price","qty","triggerPrice") if k in r})
    else:
        keep={k:v for k,v in pos.items() if k.split("|")[0] not in ("BTCUSDT","ETHUSDT","SOLUSDT","BNBUSDT","XRPUSDT")}; pos=keep; last=now
        cash=e["cash"]+fees+fund
        if not keep and not spot: assert abs(cash-lasteq)<0.02,(d.name,cash,lasteq); cash=lasteq
    n=dict(e,cash=cash,orders=orders,pos=pos,execs=[x for x in e["execs"] if int(x["execTime"])<DEC],equity_curve=curve,fees=e["fees"]-fees,funding_paid=e["funding_paid"]-fund,
           last_ms={k:(last if k in ("BTCUSDT","ETHUSDT","SOLUSDT","BNBUSDT","XRPUSDT") else now) for k in e["last_ms"]})
    lines=open(d/"actions.jsonl",encoding="utf8").read().splitlines(); keepl=[l for l in lines if json.loads(l)["t"]<CUT]
    note=dict(t=str(pd.Timestamp.now(tz="UTC")),mode="paper",op="outage_void",note="machine off 2026-10-11 17:21 UTC .. 2026-12-23: resting entries dropped, no strategy evidence in this gap; bogus catch-up fills removed (copy in artifacts/bot/_outage_20261224)",dropped_entries=len(ent),removed_log_lines=len(lines)-len(keepl))
    print(f"{d.name:20s} cash {e['cash']:.2f}->{cash:.2f} lasteq {lasteq} dropped {len(ent)} exits kept {len(orders)} pos {pos} removed lines {len(lines)-len(keepl)}")
    if act:
        t=BK/d.name; t.mkdir(parents=True,exist_ok=False)
        for f in ("exchange.json","state.json","actions.jsonl"): shutil.copy2(d/f,t/f)
        (d/"exchange.json").write_text(json.dumps(n,indent=1)); shutil.copy2(bak,d/"state.json")
        (d/"actions.jsonl").write_text("\n".join(keepl+[json.dumps(note)])+"\n",encoding="utf8")
