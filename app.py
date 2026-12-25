import pandas as pd, streamlit as st
st.set_page_config(page_title="Zippto Night Owl", layout="wide")

@st.cache_data
def load():
    d = pd.read_csv("app_orders.csv.gz", parse_dates=["ist"])
    s = pd.read_csv("data/stores.csv")
    # night store cost: 2300 per night-enabled store per night since launch, spread over that store-night's orders
    night = (d.band == "night") & (d.since_launch == 1)
    d["date"] = d.ist.dt.date
    d["store_cost"] = 0.0
    n = d[night].groupby(["store_id", "date"]).order_id.transform("size")
    d.loc[night, "store_cost"] = 2300 / n
    nights = pd.date_range("2026-09-28", d.ist.max().normalize()).date
    idle = pd.MultiIndex.from_product([s[s.night_enabled].store_id, nights], names=["store_id", "date"])
    idle = idle.difference(pd.MultiIndex.from_frame(d.loc[night, ["store_id", "date"]]))
    return d, len(idle)

d, idle = load()
st.title("Zippto Night Owl")
f = d
for col, label in [("city", "City"), ("band", "Hour band"), ("week", "Week (launch = 9)"), ("experiment_group", "Experiment group")]:
    pick = st.sidebar.multiselect(label, sorted(d[col].dropna().unique()))
    if pick:
        f = f[f[col].isin(pick)]
if f.empty:
    st.info("No orders match these filters."); st.stop()

def kpis(g):
    per_cust = g.customer_id.value_counts()
    return pd.Series({"Orders": len(g), "GMV": g.gmv.sum(), "AOV": g.gmv.mean(),
                      "Margin/order": (g.cm - g.store_cost).mean(),
                      "Repeat %": 100 * (per_cust >= 2).mean(), "On-time %": 100 * g.on_time.mean()})

k = kpis(f)
for box, (name, v) in zip(st.columns(6), k.items()):
    box.metric(name, f"{v:,.0f}" if name in ("Orders", "GMV") else f"{v:,.1f}")

metric = st.selectbox("Weekly trend", k.index)
st.line_chart(pd.DataFrame({(w, b): kpis(g) for (w, b), g in f.groupby(["week", "band"])}).T[metric].unstack())

st.subheader("Drill down: city → store → orders")
city = st.selectbox("City", sorted(f.city.unique()))
c = f[f.city == city]
st.dataframe(pd.DataFrame({s: kpis(g) for s, g in c.groupby("store_id")}).T.round(1))
store = st.selectbox("Store", sorted(c.store_id.unique()))
st.dataframe(c[c.store_id == store][["order_id", "ist", "band", "gmv", "refund", "on_time", "cm", "store_cost"]].head(1000))
if idle:
    st.caption(f"{idle} store-nights had no orders; their cost is in the report totals but not in order-level margin.")
