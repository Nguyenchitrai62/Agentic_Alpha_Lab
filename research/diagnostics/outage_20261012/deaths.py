"""Random machine deaths, 2021-09 .. 2026-09: the bot dies at a random minute with all unfilled dip bids of the 4 clocks resting and comes back after H hours.
Sizes = median engine weight per (coin, rung) of G2 (sub-account weight / 4). Nobody acts in between. Loss = marked at return.
old: no stop. sl: attached stop = deepest 8-sigma backstop x 0.995. dcp: all resting entries are cancelled 60 s after the death.
Already open positions and the book are left out (they had native stops before)."""
import json, sys, numpy as np, pandas as pd, importlib.util
from pathlib import Path
R=Path(__file__).resolve().parents[3]; H=Path(__file__).parent
s=importlib.util.spec_from_file_location("pod",R/"research/diagnostics/phase_offset_dips/phase_offset_dips.py"); pod=importlib.util.module_from_spec(s); s.loader.exec_module(pod)
M=pod.minutes(); SY=list(M); K=[2.5,3,3.5,4,5]
e=pd.read_parquet(R/"research/diagnostics/align4p/rungs_g2.parquet")
import pickle
runs=pickle.loads((R/"research/diagnostics/align4p/align4p_runs.pkl").read_bytes()); f=pd.concat([pd.DataFrame(runs[k]["G2"]["events"]) for k in range(4)]); f=f[f.kind=="rung_fill"]
W=f.groupby(["symbol","rung"]).weight.median().to_dict()
S0=pd.Timestamp("2021-06-01",tz="UTC"); E0=min(M[c].index[-1] for c in SY); idx=pd.date_range(S0,E0,freq="1min"); t0=int(S0.timestamp()//60)
A={c:M[c].reindex(idx).ffill().to_numpy(float) for c in SY}; print("missing minutes",{c:int(M[c].reindex(idx)["open"].isna().sum()) for c in SY},E0)
a0=int(pd.Timestamp("2021-09-24",tz="UTC").timestamp()//60)-t0; a1=len(idx)-20*1440
rng=np.random.default_rng(1); D=rng.integers(a0,a1,3000); out={}
for hrs in (6,24,72,24*14):
    r={k:[] for k in ("old","sl","dcp")}; G=[]
    for d in D:
        eq=dict.fromkeys(r,0.0); g=0.0
        for c in SY:
            x=A[c]; end=d+hrs*60; seg=x[d:end]; bids=[]
            for sh in range(4):
                b=((d+t0-60*sh)//240)*240+60*sh-t0   # bar open of that clock
                op=x[b-np.arange(0,361)*240,0]; sig=np.std(np.diff(op[::-1])/op[::-1][:-1])
                m=d-b
                if m>=238 or not np.isfinite(sig): continue
                for k in K:
                    lv=x[b,0]*(1-k*sig)
                    if m>5 and x[b+5:d,2].min(initial=9e9)<lv: continue   # already filled
                    bids.append((lv,W[(c,k)]/4,lv*(1-8*sig)))
            if not bids: continue
            sl=min(z[2] for z in bids)*0.995; lo=seg[:,2]; last=seg[-1,3]; hs=int(np.argmax(lo<=sl)) if (lo<=sl).any() else 10**9
            for lv,w,_ in bids:
                h=int(np.argmax(lo<lv)) if (lo<lv).any() else 10**9
                if h>=10**9: continue
                g+=w; eq["old"]+=w*(last/lv-1)
                eq["sl"]+=w*((min(sl,seg[hs,0]) if hs<10**9 else last)/lv-1)
                if h<1: eq["dcp"]+=w*((min(sl,seg[hs,0]) if hs<10**9 else last)/lv-1)
        for k in r: r[k].append(eq[k])
        G.append(g)
    out[hrs]={k:dict(mean=round(100*np.mean(v),2),p5=round(100*np.quantile(v,.05),1),p1=round(100*np.quantile(v,.01),1),worst=round(100*min(v),1),P_loss_gt20=round(100*np.mean(np.array(v)<-.2),2)) for k,v in r.items()}
    out[hrs]["gross_p95_max"]=[round(float(np.quantile(G,.95)),2),round(max(G),2)]
    print(hrs,"h",json.dumps(out[hrs]),flush=True)
(H/"deaths.json").write_text(json.dumps(out,indent=1))
