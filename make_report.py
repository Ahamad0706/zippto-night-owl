import pandas as pd, sqlite3, re
db=sqlite3.connect('zippto.db')
md=lambda t:'\n'.join(['| '+' | '.join(map(str,t.columns))+' |','|'+'---|'*len(t.columns)]+['| '+' | '.join(map(str,r))+' |' for r in t.astype(object).values])
r=["# Zippto Night Owl report","","## CFO memo","",open('memo.md').read(),"","## M1 Data quality","",md(pd.read_csv('data_quality.csv')),
"","Duplicate copies agreed on time (after IST conversion), GMV, discount, customer and store. No refund lacked a delivered order.",
"","## M2 Unit economics (since launch, ₹ per order)","",md(pd.read_csv('unit_economics.csv').rename(columns={'Unnamed: 0':'band','Unnamed: 1':'city'}).round(2)),
"","Assumptions: net revenue = 22% × (GMV − discount − refund) + delivery fee. Night store cost = ₹2,300 × 16 stores × 56 nights. If the full refunded amount is lost instead, night margin moves from about −₹24 to −₹34, so the conclusion holds.",
"","## M3 The 12 questions",""]
for n,s in re.findall(r'-- (Q\d+)\n(.*?);',open('sql/questions.sql').read(),re.S):
    r+=[f"### {n}","",md(pd.read_sql(s,db)),"","```sql",s+';',"```",""]
r+=["### Q10","","3,685 duplicate rows, counted after removing test orders.","","```python","o.duplicated(['order_id','status']).sum()","```","",
"### Q11","","102,224 raw rows (all legacy_pos).","","```python","raw.created_at.str.endswith('Z').sum()","```","",
"## M4 Experiment (per assigned user, since launch)","",md(pd.read_csv('experiment_results.csv').rename(columns={'Unnamed: 0':'metric'}).round(4)),
"","- Randomisation: 21,098 vs 20,902 users (p = 0.34); pre-launch orders per user match (p = 0.83); city mix is similar.",
"- 95% confidence intervals use normal approximation on per-user values; AOV uses the delta method. p = 0 means below 0.00005.",
"- Margin here excludes the fixed night store cost.","","Night orders per user by week (novelty check):","",md(pd.read_csv('experiment_weekly.csv')[['week','free','control','lift_pct','lo','hi','p']].round(4)),
"","## M7 AI judgment","","- AI (Claude) wrote the first version of the cleaning, SQL, experiment analysis, dashboard and this report.","- How I checked it: TODO","- One place it was wrong: TODO"]
open('report.md','w').write('\n'.join(r))
