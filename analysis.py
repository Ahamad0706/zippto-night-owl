"""Answers the 12 questions and reads out the experiment. Run after clean.py."""
import sqlite3, re, numpy as np, pandas as pd
db = sqlite3.connect('zippto.db'); q = lambda s: pd.read_sql(s, db)
for name, sql in re.findall(r'-- (Q\d+)\n(.*?);', open('sql/questions.sql').read(), re.S):
    print(name); print(q(sql).to_string(index=False))
print('Q10 duplicates removed: see data_quality.csv')
print('Q11', (pd.read_csv('data/orders.csv.gz').created_at.str.endswith('Z')).sum())

o = q('select * from orders'); e = q('select * from experiment')
o['cm'] = .22*(o.gmv-o.discount-o.refund)+o.delivery_fee-o.rider_cost_per_order-7
post, pre = o[o.since_launch==1], o[o.since_launch==0]
night = post[post.band=='night']
u = e.set_index('customer_id')
u['night_orders']=night.groupby('customer_id').size()
u['day_orders']=post[post.band=='day'].groupby('customer_id').size()
u['all_orders']=post.groupby('customer_id').size()
u['margin']=post.groupby('customer_id').cm.sum()
u['night_margin']=night.groupby('customer_id').cm.sum()
u['pre_orders']=pre.groupby('customer_id').size()
u=u.fillna({c:0 for c in ['night_orders','day_orders','all_orders','margin','night_margin','pre_orders']})
u['converted']=(u.night_orders>0).astype(float)
from math import erfc, sqrt
def compare(a,b,se):
    diff=a-b; return dict(free=a,control=b,diff=diff,lo=diff-1.96*se,hi=diff+1.96*se,lift_pct=100*diff/b,p=erfc(abs(diff/se)/sqrt(2)))
f,c=u[u.experiment_group=='free_delivery'],u[u.experiment_group=='control']
rows={}
for m in ['pre_orders','converted','night_orders','day_orders','all_orders','night_margin','margin']:
    rows[m]=compare(f[m].mean(),c[m].mean(),sqrt(f[m].var()/len(f)+c[m].var()/len(c)))
def aov(g):
    s=night[night.customer_id.isin(g.index)].groupby('customer_id').gmv.agg(['sum','size'])
    r=s['sum'].sum()/s['size'].sum(); res=s['sum']-r*s['size']
    return r, res.var()/len(s)/s['size'].mean()**2
(a,va),(b,vb)=aov(f),aov(c); rows['night_AOV']=compare(a,b,sqrt(va+vb))
res=pd.DataFrame(rows).T; print(res.round(4).to_string()); res.to_csv('experiment_results.csv')
chi=(len(f)-len(c))**2/len(u); print('SRM sizes',len(f),len(c),'p',erfc(sqrt(chi/2)))
cu=q('select * from customers').set_index('customer_id').join(u.experiment_group)
print(pd.crosstab(cu.city,cu.experiment_group,normalize='columns').round(4))
wk=[]
for w,g in night.groupby('week'):
    n=g.groupby('customer_id').size()
    a,b=n.reindex(f.index,fill_value=0),n.reindex(c.index,fill_value=0)
    wk.append(dict(week=w,**compare(a.mean(),b.mean(),sqrt(a.var()/len(a)+b.var()/len(b)))))
wk=pd.DataFrame(wk); print(wk.round(4).to_string(index=False)); wk.to_csv('experiment_weekly.csv',index=False)
# margin build-up
def build(g):
    return pd.Series(dict(orders=len(g),gmv=g.gmv.mean(),net_revenue=(.22*(g.gmv-g.discount-g.refund)+g.delivery_fee).mean(),
        rider=g.rider_cost_per_order.mean(),packaging=7,cm_before_store=g.cm.mean()))
t=pd.DataFrame({k:build(g) for k,g in post.groupby(['band','city'])}).T
nights=(pd.to_datetime(o.night_date.max())-pd.Timestamp('2026-09-28')).days+1
st=q('select city,sum(night_enabled) s from stores group by city').set_index('city').s
t['store']=[st[c]*2300*nights/t.loc[(b,c),'orders'] if b=='night' else 0 for b,c in t.index]
t['cm_per_order']=t.cm_before_store-t['store']
print(t.round(2).to_string()); t.to_csv('unit_economics.csv')
print('nights',nights,'full-refund sensitivity', (post.cm-.78*post.refund).groupby(post.band).sum(), post.groupby('band').size())
