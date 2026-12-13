import pandas as pd, numpy as np
h = pd.read_csv('hotels.csv')  # source: https://raw.githubusercontent.com/rfordatascience/tidytuesday/master/data/2020/2020-02-11/hotels.csv
log = [('Raw rows loaded', len(h))]
h['children'] = h['children'].fillna(0).astype(int); log.append(('Filled 4 blank child counts with 0', len(h)))
h['country'] = h['country'].fillna('Unknown'); log.append(('Filled 488 blank countries with "Unknown"', len(h)))
guests = h.adults + h.children + h.babies
h = h[guests > 0]; log.append(('Removed bookings with 0 guests (180)', len(h)))
h = h[(h.adr >= 0) & (h.adr <= 1000)]; log.append(('Removed negative or extreme room rates (ADR < 0 or > 1,000)', len(h)))
h = h[h.market_segment != 'Undefined']; log.append(('Removed 2 bookings with undefined market segment', len(h)))
months = ['January','February','March','April','May','June','July','August','September','October','November','December']
h['month_num'] = h.arrival_date_month.map({m:i+1 for i,m in enumerate(months)})
h['arrival_date'] = pd.to_datetime(dict(year=h.arrival_date_year, month=h.month_num, day=h.arrival_date_day_of_month))
h['nights'] = h.stays_in_weekend_nights + h.stays_in_week_nights
h['lead_time_band'] = pd.cut(h.lead_time, [-1,7,30,90,180,365,10000], labels=['0-7 days','8-30 days','31-90 days','91-180 days','181-365 days','365+ days']).astype(str)
h['status'] = np.where(h.is_canceled==1, 'Cancelled', 'Stayed')
h['room_revenue'] = np.where(h.is_canceled==0, (h.adr*h.nights).round(2), 0)
h['guests'] = h.adults + h.children + h.babies
h = h.reset_index(drop=True); h.insert(0,'booking_id', np.arange(1, len(h)+1))
cols = ['booking_id','hotel','status','is_canceled','arrival_date','arrival_date_year','month_num','lead_time','lead_time_band','nights','guests',
        'meal','country','market_segment','distribution_channel','customer_type','deposit_type','is_repeated_guest','previous_cancellations',
        'total_of_special_requests','adr','room_revenue']
h = h[cols].rename(columns={'arrival_date_year':'year','month_num':'month','is_repeated_guest':'repeat_guest','total_of_special_requests':'special_requests'})
h.to_csv('data/hotel_bookings_clean.csv', index=False)
pd.DataFrame(log, columns=['step','rows_after']).to_csv('data/cleaning_log.csv', index=False)
print(log); print(h.shape)
