# Generates the synthetic dataset used in this case study (run once; writes CSVs to ./data).
# Real company data is confidential, so this script builds realistic tables with noise and a few
# business problems for the analysis to investigate. Seeded, so the output is reproducible.
import os; os.makedirs('data', exist_ok=True)
# Simulated star-schema data for "Stride & Co." (fictional UAE footwear & accessories retailer), Jan 2025 - Nov 2026
import numpy as np, pandas as pd
rng = np.random.default_rng(11)
dates = pd.date_range('2025-01-01','2026-11-30')
stores = pd.DataFrame({'StoreKey':range(1,7),
  'StoreName':['Dubai Mall','Mall of the Emirates','Ibn Battuta Mall','City Centre Deira','Yas Mall','Online Store'],
  'City':['Dubai','Dubai','Dubai','Dubai','Abu Dhabi','UAE-wide'],
  'Channel':['Store']*5+['Online'],'StoreSizeSqm':[420,380,300,260,340,0],'OpenedYear':[2016,2017,2019,2015,2018,2021]})
store_w = np.array([.24,.2,.12,.11,.15,.18])
cats = {'Sneakers':(28,(249,649)),'Formal Shoes':(18,(299,899)),'Sandals':(16,(99,299)),'Kids':(16,(99,249)),'Bags':(14,(199,799)),'Accessories':(12,(39,199))}
brands = ['Stride Originals','Atlas Run','Marina Edit','Desert Trek','Luma Kids','Corniche']
prods=[]; k=1
for c,(n,(lo,hi)) in cats.items():
    for i in range(n):
        price = int(rng.integers(lo//10, hi//10+1)*10 - 1)
        cost = round(price*rng.uniform(.38,.5),2)
        name = {'Sneakers':['Runner','Court','Street','Knit','Trail'],'Formal Shoes':['Oxford','Derby','Loafer','Monk'],'Sandals':['Slide','Flip','Strap','Comfort'],
                'Kids':['Kids Runner','Kids Sandal','Kids Light-Up'],'Bags':['Tote','Backpack','Crossbody','Duffel'],'Accessories':['Socks 3-Pack','Wallet','Belt','Cap','Insoles']}[c]
        nm = f"{rng.choice(name)} {chr(65+i%26)}{i+1:02d}"
        prods.append((k,f'SKU-{1000+k}',nm,c,rng.choice(brands),price,cost)); k+=1
prod = pd.DataFrame(prods, columns=['ProductKey','SKU','ProductName','Category','Brand','ListPriceAED','UnitCostAED'])
# make a few story SKUs
prod.loc[prod.Category=='Sandals','ProductName'] = prod.loc[prod.Category=='Sandals','ProductName'].values
aqua = prod[prod.Category=='Sandals'].index[:3]; prod.loc[aqua,'ProductName'] = ['Aqua Slide S01','Aqua Slide S02','Aqua Slide S03']
hero = prod[prod.Category=='Sneakers'].index[:5]; prod.loc[hero,'ProductName'] = ['Atlas Runner X1','Atlas Runner X2','Court Classic C1','Knit Flow K1','Street Pro P1']
prod.loc[hero,'Brand']='Atlas Run'
pop = rng.gamma(1.3,1,len(prod)); pop[hero] *= 4.5; pop/=pop.sum()
sale_periods = [('2025-03-25','2025-04-05'),('2025-06-26','2025-07-20'),('2025-11-24','2025-12-02'),('2025-12-15','2026-01-31'),
                ('2026-03-15','2026-03-25'),('2026-06-25','2026-07-25'),('2026-11-20','2026-11-30')]
in_sale = np.zeros(len(dates),bool)
for a,b in sale_periods: in_sale |= (dates>=a)&(dates<=b)
rows=[]; tid=0
stock_out = {}  # (store, product) -> set of months with stockout for hero SKUs at Dubai Mall
for di,d in enumerate(dates):
    season = 1 + .25*np.sin((d.dayofyear-30)/365*2*np.pi) + (.35 if d.month==12 else 0) + (.2 if d.month in (3,4) else 0)
    growth = 1 + .12*(d - dates[0]).days/365
    wk = 1.25 if d.dayofweek in (4,5) else 1
    n = rng.poisson(95*season*growth*wk*(1.45 if in_sale[di] else 1))
    s_idx = rng.choice(6, n, p=store_w)
    p_idx = rng.choice(len(prod), n, p=pop)
    for s,p in zip(s_idx,p_idx):
        # Dubai Mall runs out of hero sneakers in peak months (lost sales) -> skip the sale
        if s==0 and p in hero and d.month in (11,12,1) and rng.random()<.55: continue
        c = prod.Category[p]
        disc = 0.0
        if in_sale[di]: disc = {'Formal Shoes':rng.choice([.3,.4,.5]),'Sneakers':rng.choice([.1,.2]),'Bags':rng.choice([.2,.3])}.get(c, rng.choice([.1,.2,.25]))
        elif rng.random()<.08: disc = .1   # staff/loyalty
        if s==5 and not in_sale[di] and rng.random()<.25: disc = max(disc,.15)  # online promo codes
        qty = 1 if rng.random()<.86 else 2
        rr = .04 + (.18 if p in aqua else 0) + (.07 if s==5 else 0) + (.03 if c in ('Sneakers','Formal Shoes') else 0)
        ret = qty if rng.random()<rr else 0
        tid+=1
        rows.append((tid, d.date(), int(stores.StoreKey[s]), int(prod.ProductKey[p]), qty, prod.ListPriceAED[p], disc, ret))
f = pd.DataFrame(rows, columns=['SalesLineID','Date','StoreKey','ProductKey','Quantity','UnitListPriceAED','DiscountPct','ReturnedQty'])
f = f.merge(prod[['ProductKey','UnitCostAED']], on='ProductKey')
f['GrossSalesAED'] = (f.Quantity*f.UnitListPriceAED).round(2)
f['DiscountAED'] = (f.GrossSalesAED*f.DiscountPct).round(2)
f['NetSalesAED'] = f.GrossSalesAED - f.DiscountAED
f['COGSAED'] = (f.Quantity*f.UnitCostAED).round(2)
f = f.drop(columns='UnitCostAED').sort_values('SalesLineID')
# monthly inventory snapshot (units on hand at month end)
months = pd.period_range('2025-01','2026-11',freq='M')
units = f.assign(m=pd.to_datetime(f.Date).dt.to_period('M')).groupby(['m','StoreKey','ProductKey']).Quantity.sum()
inv=[]
for m in months:
    for s in stores.StoreKey:
        for p in prod.ProductKey:
            u = units.get((m,s,p),0)
            pk = p-1
            if s==1 and pk in hero and m.month in (11,12,1): on = int(rng.integers(0,3))             # stockouts at Dubai Mall
            elif s==4 and prod.Category[pk] in ('Formal Shoes','Bags'): on = int(u*rng.uniform(6,9)+rng.integers(8,20))  # overstock at Deira
            else: on = int(u*rng.uniform(1.2,2.4)+rng.integers(2,8))
            inv.append((str(m.end_time.date()), s, p, on))
inv = pd.DataFrame(inv, columns=['SnapshotDate','StoreKey','ProductKey','UnitsOnHand'])
dd = pd.DataFrame({'Date':dates.date}); dt=pd.to_datetime(dd.Date)
dd['Year']=dt.dt.year; dd['MonthNum']=dt.dt.month; dd['Month']=dt.dt.strftime('%b'); dd['YearMonth']=dt.dt.strftime('%Y-%m')
dd['Quarter']='Q'+dt.dt.quarter.astype(str); dd['WeekdayName']=dt.dt.strftime('%a'); dd['IsWeekend']=dt.dt.dayofweek.isin([5,6]).map({True:'Yes',False:'No'})
dd['IsSalePeriod']=np.where(in_sale,'Yes','No')
for t,n in [(dd,'DimDate'),(stores,'DimStore'),(prod,'DimProduct'),(f,'FactSales'),(inv,'FactInventory')]: t.to_csv(f'data/{n}.csv',index=False)
print(len(f), len(inv), f.NetSalesAED.sum().round(0))
