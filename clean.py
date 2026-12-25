"""Clean raw Zippto data into zippto.db. Run: python clean.py"""
import pandas as pd, sqlite3
raw = pd.read_csv('data/orders.csv.gz')
log = []
def step(issue, affected, fix, before, after): log.append((issue, affected, fix, before, after))
o = raw.copy(); n = len(o)

utc = o.created_at.str.endswith('Z')
t = pd.to_datetime(o.created_at.str.replace('T', ' ').str.rstrip('Z'))
o['ist'] = t.where(~utc, t + pd.Timedelta('5h30min'))
step('UTC timestamps (legacy_pos) mixed with IST', int(utc.sum()), 'Added 5h30m to Z-stamped rows', n, n)

names = {'bengaluru':'Bengaluru','bangalore':'Bengaluru','blr':'Bengaluru','mumbai':'Mumbai','bombay':'Mumbai',
         'gurugram':'Gurugram','gurgaon':'Gurugram','hyderabad':'Hyderabad','hyd':'Hyderabad'}
city = o.city.str.strip().str.lower().map(names)
assert city.notna().all()
step('City spelling variants', int((city != o.city).sum()), 'Mapped to 4 city names', n, n)
o['city'] = city

test = o.is_test | o.customer_id.str.startswith('C_TEST')
o = o[~test]
step('Test orders', int(test.sum()), 'Removed (is_test or C_TEST customer)', n, len(o)); n = len(o)

# same order can arrive from both systems; keep the app row
o = o.sort_values('source_system', kind='stable')
dup = o.duplicated(['order_id', 'status'])
conflict = o.groupby(['order_id','status'])[['ist','gmv','discount','customer_id','store_id']].nunique().gt(1).sum()
print('conflicts between duplicate copies:\n', conflict)
o = o[~dup]
step('Duplicate order rows', int(dup.sum()), 'Kept one row per order_id + status', n, len(o)); n = len(o)

ref = o[o.status == 'REFUNDED'].copy()
ref['order_id'] = ref.order_id.str.replace('-R$', '', regex=True)
refunds = (-ref.groupby('order_id').gmv.sum()).rename('refund')
d = o[o.status == 'DELIVERED'].merge(refunds, on='order_id', how='left').fillna({'refund': 0})
step('Refunds as negative rows', len(ref), 'Moved to a refund column on the original order', n, n - len(ref))
n -= len(ref)
step('Cancelled orders', int((o.status == 'CANCELLED').sum()), 'Excluded (delivered only)', n, len(d))
print('refunds without a delivered order:', (~refunds.index.isin(d.order_id)).sum())

d['hour'] = d.ist.dt.hour
d['band'] = (d.hour < 4).map({True:'night', False:'day'})
d['since_launch'] = (d.ist >= '2026-09-28').astype(int)
d['night_date'] = d.ist.dt.strftime('%Y-%m-%d')
d['week'] = (d.ist.dt.normalize() - pd.Timestamp('2026-08-03')).dt.days // 7 + 1
d['on_time'] = (d.delivered_minutes <= d.promised_minutes).astype(int)

rc = pd.read_csv('data/cost_rider_by_hour.csv')
d = d.merge(rc, on='hour', how='left')
db = sqlite3.connect('zippto.db')
d['ist'] = d.ist.astype(str)
d.drop(columns=['created_at']).to_sql('orders', db, index=False, if_exists='replace')
for f, name in [('stores','stores'), ('customers','customers'), ('experiment_assignment','experiment')]:
    pd.read_csv(f'data/{f}.csv').to_sql(name, db, index=False, if_exists='replace')
pd.DataFrame(log, columns=['issue','rows_affected','fix','rows_before','rows_after']).to_csv('data_quality.csv', index=False)
print(pd.read_csv('data_quality.csv').to_string())
print(d[['gmv','delivered_minutes','refund']].describe(), d.ist.min(), d.ist.max(), d.order_id.duplicated().sum())
print(d.groupby(['since_launch','band']).agg(n=('order_id','size'),fee=('delivery_fee','mean'),disc=('discount','mean')))
s=d.merge(pd.read_csv('data/stores.csv')[['store_id','night_enabled','city']],on='store_id',suffixes=('','_s'))
print('city mismatch',(s.city!=s.city_s).sum()); print('night at non-night store', ((s.band=='night')&~s.night_enabled).sum())
e=d.merge(pd.read_csv('data/experiment_assignment.csv'),on='customer_id')
print(e[e.since_launch==1].groupby(['experiment_group','band','delivery_fee']).size())
g = pd.read_csv('data/experiment_assignment.csv')[['customer_id','experiment_group']]
a = d.merge(g, on='customer_id', how='left')
a['cm'] = .22*(a.gmv-a.discount-a.refund)+a.delivery_fee-a.rider_cost_per_order-7
a[['order_id','customer_id','store_id','city','ist','week','band','experiment_group','gmv','refund','on_time','cm','since_launch']].to_csv('app_orders.csv.gz', index=False)
