import itertools, json, pickle, numpy as np, pandas as pd
from pathlib import Path
R=Path(__file__).resolve().parents[3]; h=pd.read_parquet(R/"research/tournament/ext/hourly_ext.parquet",columns=["t","open","close","sym"]); S=["BTCUSDT","ETHUSDT","SOLUSDT","BNBUSDT","XRPUSDT"]; h=h[h.sym.isin(S)]
C=np.log(h.pivot(index="t",columns="sym",values="close").sort_index()); O=np.log(h.pivot(index="t",columns="sym",values="open").sort_index()); a,z1=pd.Timestamp("2021-09-24",tz="UTC"),pd.Timestamp("2025-09-24",tz="UTC")
runs=pickle.loads((R/"research/diagnostics/align4p/align4p_runs.pkl").read_bytes()); g2=pd.concat([pd.Series(runs[s]["G2"]["eq"],index=pd.to_datetime(runs[s]["G2"]["t"],utc=True)).resample("1D").last().ffill().pct_change().fillna(0) for s in range(4)],axis=1).mean(axis=1)
def pair(x,y,filt):
    s=C[x]-C[y]; m,sd=s.rolling(720,min_periods=600).mean(),s.rolling(720,min_periods=600).std(); z=((s-m)/sd).to_numpy(); so=(O[x]-O[y]).to_numpy(); n=len(s); ok=np.ones(n,bool)
    if filt: d=s.diff(); l=s.shift(1); w=4320; b=d.rolling(w,min_periods=w//2).cov(l)/l.rolling(w,min_periods=w//2).var(); ok=((b<0)&(-np.log(2)/np.log1p(b.clip(-.99,-1e-9))<240)).to_numpy()
    r=np.zeros(n); pos=0; t0=0; k=0; t=C.index
    for i in range(1,n-1):
        if pos: r[i]+=pos*(so[i+1]-so[i])-0.0003/24          # held over [open i, open i+1]
        if t[i]<a or not np.isfinite(z[i]): continue
        if pos and (abs(z[i])<=.5 or z[i]*pos>0 or i-t0>=336 or abs(z[i])>=5): r[i+1]-=2*.00075; pos=0
        elif not pos and 2.5<=abs(z[i])<5 and ok[i]: pos=-int(np.sign(z[i])); t0=i; r[i+1]-=2*.00075; k+=1
    return pd.Series(r,index=t)[a:z1],k
for name,f in (("P1",False),("P2",True)):
    q=[pair(x,y,f) for x,y in itertools.combinations(S,2)]; d=(sum(p for p,_ in q)*0.1).resample("1D").sum(); e=(1+d).cumprod(); y=[(1+d[a+pd.Timedelta(days=365*i):a+pd.Timedelta(days=365*(i+1)-1)]).prod()**(1/12)-1 for i in range(4)]
    j=pd.concat([d,g2],axis=1).dropna(); print(name,"trades",sum(k for _,k in q),"%/mo",round(100*(e.iloc[-1]**(1/48)-1),2),"Sharpe",round(d.mean()/d.std()*365**.5,2),"DD",round(100*(1-e/e.cummax()).max(),1),"years",[round(100*v,2) for v in y],"corr",round(j.corr().iloc[0,1],2))
