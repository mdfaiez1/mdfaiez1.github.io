import pandas as pd, numpy as np, matplotlib.pyplot as plt, matplotlib.ticker as mt, json
from pstyle import *; setup()
f=pd.read_csv('data/FactSales.csv',parse_dates=['Date']); p=pd.read_csv('data/DimProduct.csv'); s=pd.read_csv('data/DimStore.csv')
d=pd.read_csv('data/DimDate.csv',parse_dates=['Date']); inv=pd.read_csv('data/FactInventory.csv',parse_dates=['SnapshotDate'])
f=f.merge(p,on='ProductKey').merge(s,on='StoreKey').merge(d[['Date','IsSalePeriod','YearMonth']],on='Date')
k=f.ReturnedQty/f.Quantity
f['RetAED']=k*f.NetSalesAED; f['NetAR']=f.NetSalesAED-f.RetAED; f['COGSAR']=f.COGSAED*(1-k); f['GP']=f.NetAR-f.COGSAR
E={}
E['Net Sales After Returns (AED)']=round(f.NetAR.sum()); E['Gross Margin %']=round(100*f.GP.sum()/f.NetAR.sum(),1)
E['Discount %']=round(100*f.DiscountAED.sum()/f.GrossSalesAED.sum(),1); E['Return Rate %']=round(100*f.ReturnedQty.sum()/f.Quantity.sum(),1)
E['Units Sold']=int(f.Quantity.sum())
y=f[f.Date.dt.year==2026]; ly=f[(f.Date>='2025-01-01')&(f.Date<='2025-11-30')]
E['YoY % (Jan–Nov 2026 vs 2025)']=round(100*(y.NetAR.sum()/ly.NetAR.sum()-1),1)
cg=f.groupby(['Category','IsSalePeriod']).apply(lambda x: 100*x.GP.sum()/x.NetAR.sum()).unstack().round(1)
E['Formal Shoes margin, sale vs normal']=f"{cg.loc['Formal Shoes','Yes']}% vs {cg.loc['Formal Shoes','No']}%"
E['Discounts given (AED)']=round(f.DiscountAED.sum())
aq=f[f.ProductName.str.startswith('Aqua Slide')]; E['Aqua Slide return rate %']=round(100*aq.ReturnedQty.sum()/aq.Quantity.sum(),1); E['Aqua Slide refunds (AED)']=round(aq.RetAED.sum())
on=f[f.StoreName=='Online Store']; E['Online return rate %']=round(100*on.ReturnedQty.sum()/on.Quantity.sum(),1)
st=f[f.StoreName!='Online Store']; E['Store return rate %']=round(100*st.ReturnedQty.sum()/st.Quantity.sum(),1)
# lost hero sales at Dubai Mall in Nov-Jan: compare share of hero units vs Feb-Oct
hero=['Atlas Runner X1','Atlas Runner X2','Court Classic C1','Knit Flow K1','Street Pro P1']
dm=f[(f.StoreName=='Dubai Mall')]; others=f[(f.StoreName.isin(['Mall of the Emirates','Yas Mall']))]
peak=lambda x: x[x.Date.dt.month.isin([11,12,1])]; norm=lambda x: x[~x.Date.dt.month.isin([11,12,1])]
ratio_norm = norm(dm[dm.ProductName.isin(hero)]).Quantity.sum()/norm(others[others.ProductName.isin(hero)]).Quantity.sum()
exp_peak = peak(others[others.ProductName.isin(hero)]).Quantity.sum()*ratio_norm
act_peak = peak(dm[dm.ProductName.isin(hero)]).Quantity.sum()
avgp = dm[dm.ProductName.isin(hero)].pipe(lambda x: x.NetAR.sum()/x.Quantity.sum())
E['Dubai Mall hero sneakers: est. lost units (Nov–Jan peaks)']=int(exp_peak-act_peak); E['Est. lost sales (AED)']=round((exp_peak-act_peak)*avgp)
il=inv[inv.SnapshotDate=='2026-11-30'].merge(p,on='ProductKey').merge(s,on='StoreKey')
daily=f[f.Date>='2026-09-01'].groupby(['StoreName','Category']).Quantity.sum()/91
doc=(il.groupby(['StoreName','Category']).UnitsOnHand.sum()/daily).unstack().round(0)
E['Deira days of cover: Bags / Formal Shoes']=f"{int(doc.loc['City Centre Deira','Bags'])} / {int(doc.loc['City Centre Deira','Formal Shoes'])} days"
il['val']=il.UnitsOnHand*il.UnitCostAED; E['Stock value at cost, 30 Nov 2026 (AED)']=round(il.val.sum())
json.dump(E,open('expected_values.json','w'),indent=1); print(json.dumps(E,indent=1))

# ---------- Preview 1: overview ----------
fig=plt.figure(figsize=(14,8.2)); gs=fig.add_gridspec(3,3,height_ratios=[.55,1.6,1.6],hspace=.55,wspace=.5)
cards=[('Net sales (after returns)',f"AED {E['Net Sales After Returns (AED)']/1e6:.1f}M"),('Gross margin',f"{E['Gross Margin %']}%"),('Return rate',f"{E['Return Rate %']}%")]
for i,(t,v) in enumerate(cards):
    ax=fig.add_subplot(gs[0,i]); ax.axis('off'); ax.add_patch(plt.Rectangle((0,0),1,1,color=LIGHT,transform=ax.transAxes))
    ax.text(.05,.68,t,fontsize=11,color='#555',transform=ax.transAxes); ax.text(.05,.18,v,fontsize=22,fontweight='bold',color=NAVY,transform=ax.transAxes)
ax=fig.add_subplot(gs[1,:2]); m=f.groupby('YearMonth').agg(net=('NetAR','sum'),gp=('GP','sum')); m['gm']=100*m.gp/m.net
ax.bar(range(len(m)),m.net/1e6,color=BLUE,width=.7); ax.set_xticks(range(0,len(m),2),[x[2:] for x in m.index[::2]],rotation=0,fontsize=9)
ax.set_title('Net sales by month (AED M) and gross margin %'); a2=ax.twinx(); a2.plot(range(len(m)),m.gm,color=RED,lw=2.2,marker='o',ms=3); a2.set_ylim(35,60); a2.grid(False)
a2.yaxis.set_major_formatter(mt.PercentFormatter(decimals=0)); a2.spines['right'].set_visible(True)
ax=fig.add_subplot(gs[1,2]); sb=f.groupby('StoreName').NetAR.sum().sort_values()/1e6; ax.barh(sb.index,sb.values,color=TEAL); ax.set_title('Net sales by store (AED M)'); ax.grid(axis='y',visible=False)
ax=fig.add_subplot(gs[2,:2]); cat=f.groupby('Category').apply(lambda x: pd.Series({'net':x.NetAR.sum()/1e6,'gm':100*x.GP.sum()/x.NetAR.sum()})).sort_values('net',ascending=False)
ax.bar(cat.index,cat.net,color=BLUE,width=.6); ax.set_title('Net sales (AED M) and gross margin % by category')
for i,(n,g) in enumerate(zip(cat.net,cat.gm)): ax.text(i,n+.15,f'{g:.0f}% GM',ha='center',fontsize=9,color=NAVY,fontweight='bold')
ax.set_ylim(0,cat.net.max()*1.18)
ax=fig.add_subplot(gs[2,2]); ch=f.assign(ch=np.where(f.StoreName=='Online Store','Online','Stores')).groupby(['YearMonth','ch']).NetAR.sum().unstack()
share=100*ch['Online']/ch.sum(axis=1); ax.plot(range(len(share)),share,color=AMBER,lw=2.4); ax.set_xticks(range(0,len(share),4),[x[2:] for x in share.index[::4]],fontsize=9)
ax.yaxis.set_major_formatter(mt.PercentFormatter(decimals=0)); ax.set_title('Online share of net sales')
fig.suptitle('Stride & Co. · Executive overview',x=.06,ha='left',fontsize=15,fontweight='bold',color=NAVY,y=.99)
save(fig,'p1_overview')

# ---------- Preview 2: margin leak ----------
fig,axes=plt.subplots(1,3,figsize=(15,4.6))
c=cg[['No','Yes']].sort_values('Yes'); c.columns=['Normal days','Sale periods']; c.plot.barh(ax=axes[0],color=[TEAL,RED],width=.75)
axes[0].set_title('Gross margin %: sale periods vs normal'); axes[0].set_ylabel(''); axes[0].xaxis.set_major_formatter(mt.PercentFormatter(decimals=0)); axes[0].legend(loc='upper center',bbox_to_anchor=(.5,-.1),ncol=2,fontsize=9)
pr=f.groupby('ProductName').agg(q=('Quantity','sum'),r=('ReturnedQty','sum')); pr=pr[pr.q>200]; pr['rr']=100*pr.r/pr.q; pr=pr.sort_values('rr').tail(8)
axes[1].barh(pr.index,pr.rr,color=[RED if 'Aqua' in i else GREY for i in pr.index]); axes[1].set_title('Highest return rates (SKUs with 200+ units)')
axes[1].xaxis.set_major_formatter(mt.PercentFormatter(decimals=0)); axes[1].grid(axis='y',visible=False)
rs=(100*f.groupby('StoreName').ReturnedQty.sum()/f.groupby('StoreName').Quantity.sum()).sort_values()
axes[2].barh(rs.index,rs.values,color=[AMBER if 'Online' in i else GREY for i in rs.index]); axes[2].set_title('Return rate by store'); axes[2].xaxis.set_major_formatter(mt.PercentFormatter(decimals=0)); axes[2].grid(axis='y',visible=False)
plt.tight_layout(); save(fig,'p1_margin_leak')

# ---------- Preview 3: inventory ----------
fig,axes=plt.subplots(1,2,figsize=(14,4.6))
hm=f[f.ProductName.isin(hero)]; hm=hm[hm.StoreName.isin(['Dubai Mall','Mall of the Emirates','Yas Mall'])]
t=hm.groupby([hm.Date.dt.month,'StoreName']).Quantity.sum().unstack()
for col,cc in zip(['Dubai Mall','Mall of the Emirates','Yas Mall'],[RED,BLUE,TEAL]): axes[0].plot(t.index,t[col],marker='o',lw=2.3,color=cc,label=col)
axes[0].set_xticks(range(1,13),['J','F','M','A','M','J','J','A','S','O','N','D']); axes[0].legend(fontsize=9); axes[0].set_title('Top 5 sneakers: units sold by calendar month')
axes[0].axvspan(.5,1.5,color=RED,alpha=.07); axes[0].axvspan(10.5,12.5,color=RED,alpha=.07); axes[0].text(11.5,axes[0].get_ylim()[1]*.92,'Dubai Mall\nstockouts',ha='center',color=RED,fontsize=9,fontweight='bold')
dd2=doc[['Sneakers','Formal Shoes','Bags','Sandals']]
im=axes[1].imshow(dd2.values,cmap='RdYlGn_r',vmin=30,vmax=300,aspect='auto'); axes[1].grid(False)
axes[1].set_xticks(range(dd2.shape[1]),dd2.columns); axes[1].set_yticks(range(len(dd2)),dd2.index)
for i in range(dd2.shape[0]):
    for j in range(dd2.shape[1]): axes[1].text(j,i,f'{dd2.values[i,j]:.0f}',ha='center',va='center',fontsize=10,fontweight='bold',color='white' if dd2.values[i,j]>200 or dd2.values[i,j]<45 else NAVY)
axes[1].set_title('Days of stock cover, 30 Nov 2026 (red = overstock)')
plt.tight_layout(); save(fig,'p1_inventory')
