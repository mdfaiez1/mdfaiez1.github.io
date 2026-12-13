# Generates the synthetic dataset used in this case study (run once; writes CSVs to ./data).
# Real company data is confidential, so this script builds realistic tables with noise and a few
# business problems for the analysis to investigate. Seeded, so the output is reproducible.
import os; os.makedirs('data', exist_ok=True)
# Simulated membership data for "FitHub UAE" (fictional gym chain with app), Jan 2025 - Nov 2026
import numpy as np, pandas as pd
rng = np.random.default_rng(7)
months = pd.period_range('2025-01','2026-11',freq='M')
N = 9000
sig_idx = rng.integers(0, len(months)-2, N)          # signups Jan 2025 - Sep 2026
plan = rng.choice(['Monthly','Quarterly','Annual'], N, p=[.58,.17,.25])
chan = rng.choice(['Instagram promo','Google search','Referral','Corporate partner','Walk-in'], N, p=[.27,.22,.18,.15,.18])
branch = rng.choice(['Dubai Marina','JLT','Business Bay','Al Barsha','Deira','Abu Dhabi Reem'], N, p=[.2,.17,.18,.15,.14,.16])
age = rng.choice(['18-24','25-34','35-44','45+'], N, p=[.22,.42,.24,.12])
onboard = rng.random(N) < np.where(chan=='Corporate partner',.7,.45)
price = np.select([plan=='Monthly',plan=='Quarterly'],[349,299],249)   # AED per month equivalent
cust = pd.DataFrame({'customer_id':[f'C{100000+i}' for i in range(N)],'signup_month':[str(months[i]) for i in sig_idx],
    'plan':plan,'acquisition_channel':chan,'home_branch':branch,'age_band':age,'onboarding_session':np.where(onboard,'Yes','No'),'monthly_fee_aed':price})
act=[]; churn_month=[None]*N; reason=[None]*N
reasons = ['Not using enough','Price','Moved / relocated','Payment failed','Found another gym','Injury / health']
for i in range(N):
    eng = rng.normal(0,1)                               # latent engagement
    base_visits = max(1.5, 9 + 3*eng + (2 if onboard[i] else 0) - (1.5 if chan[i]=='Instagram promo' else 0))
    v_prev = None; decline = 0
    for t in range(sig_idx[i], len(months)):
        ten = t - sig_idx[i]
        # engagement fades over time, faster for low-engagement members
        lam = base_visits * (1 - min(.6, ten*(.035 - .015*eng)))
        if decline: lam *= .45
        visits = rng.poisson(max(.3,lam))
        payfail = int(rng.random() < (.06 if plan[i]=='Monthly' else .02))
        tickets = rng.poisson(.15 + .25*(visits<3))
        act.append((cust.customer_id[i], str(months[t]), ten, visits, payfail, tickets))
        if t == len(months)-1: break
        # hazard of cancelling at end of this month
        z = -3.3 + .9*(plan[i]=='Monthly') - .2*(plan[i]=='Annual') + .7*(chan[i]=='Instagram promo') - .55*(chan[i]=='Referral') \
            - .45*onboard[i] - .16*min(visits,12) + 1.1*payfail + .35*min(tickets,3) + .8*(ten==0)*(chan[i]=='Instagram promo') + .9*decline
        # annual/quarterly can only leave at renewal points
        can_leave = plan[i]=='Monthly' or (plan[i]=='Quarterly' and ten%3==2) or (plan[i]=='Annual' and ten%12==11)
        p = 1/(1+np.exp(-z)) * (1 if plan[i]=='Monthly' else ((2.2 if plan[i]=='Quarterly' else 7) if can_leave else 0))
        # a visible decline usually starts 1-2 months before leaving
        if not decline and rng.random() < 1.6*p: decline = 1; continue
        if can_leave and rng.random() < p*(1.8 if decline else .4):
            churn_month[i] = str(months[t]); 
            reason[i] = 'Payment failed' if payfail and rng.random()<.6 else rng.choice(reasons,p=[.36,.24,.14,.04,.14,.08])
            break
cust['status'] = np.where(pd.Series(churn_month).notna(),'Cancelled','Active')
cust['cancel_month'] = churn_month; cust['cancel_reason'] = reason
activity = pd.DataFrame(act, columns=['customer_id','month','tenure_month','gym_visits','payment_failed','support_tickets'])
cust.to_csv('data/members.csv', index=False); activity.to_csv('data/monthly_activity.csv', index=False)
print(cust.status.value_counts(normalize=True).round(3).to_dict(), len(activity))
print(cust.groupby('plan').status.apply(lambda s:(s=='Cancelled').mean()).round(3).to_dict())
print(cust.groupby('acquisition_channel').status.apply(lambda s:(s=='Cancelled').mean()).round(3).to_dict())
print(cust.groupby('onboarding_session').status.apply(lambda s:(s=='Cancelled').mean()).round(3).to_dict())
m=activity.merge(cust[['customer_id','cancel_month']],on='customer_id'); 
print('avg visits overall', activity.gym_visits.mean().round(2))
