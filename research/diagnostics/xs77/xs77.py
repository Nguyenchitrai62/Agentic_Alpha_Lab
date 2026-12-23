"""Score the three registered rows (PLAN.md).  xs77.py dev | final <ROW>"""
import json, pickle, sys, numpy as np, pandas as pd
from pathlib import Path
H=Path(__file__).resolve().parent; p=pd.read_parquet(H/"panel.parquet"); U=lambda c: p.pivot(index="day",columns="sym",values=c).sort_index()
C,P,Q=U("close"),U("p10"),U("qv"); last=C.apply(pd.Series.last_valid_index); days=C.index
R=np.log(C).diff(); VOL=R.rolling(30,min_periods=25).std(); HIST=C.notna().cumsum(); QV=Q.rolling(30,min_periods=20).median(); MOM=np.log(C/C.shift(28)); b=R["BTCUSDT"]
BETA=pd.DataFrame({s:R[s].rolling(60,min_periods=50).cov(b)/b.rolling(60,min_periods=50).var() for s in C})
M=P.fillna(C.shift(1)).ffill()                      # a delisted / missing coin is marked at its last price
COST,FUND=0.00105,0.0003                     # 0.055 % + 0.05 % per side
def weights(row,d):
    y=d-pd.Timedelta(days=1); ok=(HIST.loc[y]>=90)&C.loc[y].notna()&P.loc[d].notna()&VOL.loc[y].gt(0)&MOM.loc[y].notna()&BETA.loc[y].notna()
    q=QV.loc[:y].iloc[-1] if QV.loc[y].notna().sum()>=40 else QV.ffill(limit=120).loc[y]; u=q[ok].nlargest(40).index
    m,v=MOM.loc[y,u]/VOL.loc[y,u],-VOL.loc[y,u]; s={"MOM":m,"LOWVOL":v,"COMB":m.rank()+v.rank()}[row]; n=max(1,len(u)//5); iv=1/VOL.loc[y]
    L,S=s.nlargest(n).index,s.nsmallest(n).index; wl,ws=iv[L]/iv[L].sum(),iv[S]/iv[S].sum(); a=0.5
    if row=="LOWVOL": bl,bs=max(.1,float((wl*BETA.loc[y,L]).sum())),max(.1,float((ws*BETA.loc[y,S]).sum())); a=bs/(bl+bs)
    return pd.concat([wl*a,-ws*(1-a)])
def run(row,start,end):
    out=[]
    for k in range(7):
        g=pd.date_range(start,end,freq="D"); reb=[d for d in g if d.weekday()==k]; eq=pd.Series(np.nan,index=g); e=1.0; old=pd.Series(dtype=float); eq.iloc[0]=1.0; to=0
        for i,d in enumerate(reb):
            w=weights(row,d); x=reb[i+1] if i+1<len(reb) else g[-1]; t=w.sub(old,fill_value=0).abs().sum(); to+=t; e*=1-COST*t
            m=M.loc[d:x,w.index]; pnl=(m/m.iloc[0]-1)@w; f=FUND*w[w>0].sum()*np.arange(len(m)); path=e*(1+pnl-f); eq.loc[d:x]=path.to_numpy(); r=path.iloc[-1]/e; old=w*(m.iloc[-1]/m.iloc[0])/r; e=float(path.iloc[-1])
        out.append(eq.ffill().rename(k)); 
    E=pd.concat(out,axis=1); return E.pct_change().fillna(0).mean(axis=1),E,to/len(reb)
def st(r):
    q=(1+r).cumprod(); return dict(mo=round(100*(q.iloc[-1]**(30.4/len(r))-1),2),sharpe=round(float(r.mean()/r.std()*np.sqrt(365)),2),dd=round(100*float((1-q/q.cummax()).max()),1))
runs=pickle.loads((H.parent/"align4p/align4p_runs.pkl").read_bytes())
g2=pd.concat([pd.Series(runs[s]["G2"]["eq"],index=pd.to_datetime(runs[s]["G2"]["t"],utc=True)).resample("1D").last().ffill().pct_change().fillna(0) for s in range(4)],axis=1).mean(axis=1)
Y=[pd.Timestamp(f"{y}-09-24",tz="UTC") for y in range(2021,2027)]; res={}
print("coins",C.shape[1],"days",len(days),"holes in marks",int((C.isna()&(HIST>0)&pd.DataFrame({s:days<=last[s] for s in C},index=days)).sum().sum()))
if sys.argv[1]=="dev":
    for row in ("MOM","LOWVOL","COMB"):
        r,E,to=run(row,Y[0],Y[4]); yr=[st(r[(r.index>=Y[i])&(r.index<Y[i+1])]) for i in range(4)]; j=pd.concat([r,g2],axis=1).dropna()
        gross=r.mean()*365*100; res[row]=dict(all=st(r),years=yr,corr=round(float(j.corr().iloc[0,1]),3),turnover_week=round(to,2),clock_mo=[round(100*(E[k].iloc[-1]**(30.4/len(E))-1),2) for k in range(7)])
        res[row]["pass"]=bool(res[row]["all"]["sharpe"]>=1 and sum(y["mo"]<0 for y in yr)<=1 and abs(res[row]["corr"])<.3); print(row,json.dumps(res[row]),flush=True)
else:
    row=sys.argv[2]
    for n,a,z in (("last",Y[4],Y[5]),("unseen",Y[5],pd.Timestamp("2026-12-22",tz="UTC"))): r,E,_=run(row,a,z); res[n]=st(r); print(row,n,res[n])
(H/f"result_{'_'.join(sys.argv[1:])}.json").write_text(json.dumps(res,indent=1))
