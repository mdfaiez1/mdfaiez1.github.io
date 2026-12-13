# Generates the synthetic dataset used in this case study (run once; writes CSVs to ./data).
# Real company data is confidential, so this script builds realistic tables with noise and a few
# business problems for the analysis to investigate. Seeded, so the output is reproducible.
import os; os.makedirs('data', exist_ok=True)
# Simulated e-commerce data for "NoorMart" (fictional UAE online store), Jul-Oct 2026
import numpy as np, pandas as pd
rng = np.random.default_rng(42)
days = pd.date_range('2026-06-01','2026-10-31')
emirates = ['Dubai','Abu Dhabi','Sharjah','Ajman','Ras Al Khaimah','Fujairah','Umm Al Quwain']
em_p = [.42,.25,.18,.06,.05,.025,.015]
cats = {'Electronics':(420,180),'Fashion':(160,60),'Beauty':(95,35),'Home & Kitchen':(210,90),'Groceries':(75,25)}
cat_p_before = [.24,.26,.16,.16,.18]
cat_p_after  = [.19,.27,.17,.15,.22]   # mix shift to cheaper categories in Oct
# users
N_USERS = 42000
signup_days = pd.date_range('2026-01-01','2026-10-31')
w = np.linspace(1,1.6,len(signup_days)); w/=w.sum()
users = pd.DataFrame({'user_id':np.arange(1,N_USERS+1),
    'signup_date':rng.choice(signup_days,N_USERS,p=w),
    'emirate':rng.choice(emirates,N_USERS,p=em_p),
    'acq_channel':rng.choice(['Organic Search','Paid Social','Paid Search','Referral','Email'],N_USERS,p=[.3,.28,.2,.12,.1])})
users['signup_date']=pd.to_datetime(users['signup_date']).dt.date
rows=[]; orders=[]; items=[]; sid=0; oid=0
release = pd.Timestamp('2026-10-03')
for d in days:
    dow = d.dayofweek
    base = 900*(1.12 if dow in (4,5) else 1.0)*(1+0.01*(d.month-6))
    n = rng.poisson(base)
    elig = users[pd.to_datetime(users.signup_date)<=d].user_id.values
    uids = rng.choice(elig, n)
    device = rng.choice(['Mobile App','Mobile Web','Desktop'], n, p=[.48,.27,.25])
    channel = rng.choice(['Organic Search','Paid Social','Paid Search','Direct','Email'], n, p=[.28,.24,.18,.2,.1])
    after = d>=release
    p_view = np.where(device=='Desktop',.78,.74)
    p_cart = np.full(n,.30)
    p_chk  = np.where(device=='Desktop',.62,.58)
    p_buy  = np.where(device=='Desktop',.70,.66)
    if after:
        p_buy = np.where(device=='Mobile App', .495, p_buy)  # payment step bug after app v5.2 release
    v = rng.random(n)<p_view; c = v&(rng.random(n)<p_cart); k = c&(rng.random(n)<p_chk); b = k&(rng.random(n)<p_buy)
    for i in range(n):
        sid+=1
        rows.append((sid,int(uids[i]),d.date(),device[i],channel[i],int(v[i]),int(c[i]),int(k[i]),int(b[i])))
        if b[i]:
            oid+=1
            nitems = rng.choice([1,2,3,4],p=[.55,.28,.12,.05])
            cp = cat_p_after if after else cat_p_before
            tot=0; disc=0
            for _ in range(nitems):
                cat = rng.choice(list(cats),p=cp); mu,sd = cats[cat]
                price = round(max(15,rng.normal(mu,sd)),2); qty=1
                dsc = round(price*rng.choice([0,0,0,.1,.2]),2)
                ref = rng.random() < (0.09 if (cat=='Electronics' and after) else 0.035)
                items.append((oid,cat,price,qty,dsc,int(ref)))
                tot+=price; disc+=dsc
            orders.append((oid,sid,int(uids[i]),d.date(),device[i],round(tot,2),round(disc,2)))
sessions = pd.DataFrame(rows,columns=['session_id','user_id','session_date','device','traffic_channel','viewed_product','added_to_cart','started_checkout','purchased'])
o = pd.DataFrame(orders,columns=['order_id','session_id','user_id','order_date','device','gross_amount','discount_amount'])
it = pd.DataFrame(items,columns=['order_id','category','unit_price','quantity','discount','refunded'])
it.insert(0,'order_item_id',np.arange(1,len(it)+1))
users.to_csv('data/users.csv',index=False); sessions.to_csv('data/sessions.csv',index=False)
o.to_csv('data/orders.csv',index=False); it.to_csv('data/order_items.csv',index=False)
print(len(users),len(sessions),len(o),len(it))
