import pandas as pd, plotly.express as px, streamlit as st
st.set_page_config(page_title='Zippto Night Owl', layout='wide')
BANDS = {'00–04 night': range(0, 4), '06–12': range(4, 12), '12–17': range(12, 17), '17–21': range(17, 21), '21–24': range(21, 24)}

@st.cache_data
def load():
    o = pd.read_parquet('data/orders.parquet'); s = pd.read_parquet('data/store_nights.parquet')
    o['week_no'] = (o.ts - pd.Timestamp('2026-08-03')).dt.days // 7 + 1
    o['band'] = o.hr.map({h: b for b, hs in BANDS.items() for h in hs})
    # night store cost: each store-week's cost is split over that store-week's night orders
    s['week_no'] = (pd.to_datetime(s.night) - pd.Timestamp('2026-08-03')).dt.days // 7 + 1
    cost = s.groupby(['store_id', 'week_no']).store_cost.sum()
    night = o.since_launch & (o.period == 'night'); key = o[night].groupby(['store_id', 'week_no']).size()
    o['store_cost'] = 0.0
    o.loc[night, 'store_cost'] = pd.MultiIndex.from_frame(o.loc[night, ['store_id', 'week_no']]).map(cost / key)
    o['margin'] = o.net_revenue - o.rider_cost - o.packaging - o.store_cost
    o['on_time'] = o.delivered_minutes <= o.promised_minutes
    return o

o = load()
st.title('Zippto Night Owl: do late-night orders make money?')
with st.sidebar:
    cities = st.multiselect('City', sorted(o.city.unique()), placeholder='All cities')
    bands = st.multiselect('Hour band (IST)', list(BANDS), placeholder='All hours')
    w = st.slider('Week (night launched in week 9)', 1, 16, (9, 16))
    groups = st.multiselect('Experiment group', ['control', 'free_delivery'], placeholder='Both groups')
    refunds = st.checkbox('Deduct refunds from margin')
f = o[o.week_no.between(*w)]
for col, sel in [('city', cities), ('band', bands), ('grp', groups)]:
    if sel: f = f[f[col].isin(sel)]

st.subheader('Drill down')
c1, c2 = st.columns(2)
city = c1.selectbox('City to open', ['All cities'] + sorted(f.city.unique()))
if city != 'All cities': f = f[f.city == city]
store = c2.selectbox('Store to open', ['All stores'] + sorted(f.store_id.unique()), disabled=city == 'All cities')
if store != 'All stores': f = f[f.store_id == store]
if f.empty:
    st.info('No orders match these filters. Widen the week range or clear a filter.'); st.stop()
if refunds: f = f.assign(margin=f.margin - f.refunded)

def summary(x):
    return pd.Series({'Orders': len(x), 'GMV (₹)': x.gmv.sum(), 'AOV (₹)': x.gmv.mean(), 'Margin per order (₹)': x.margin.mean(),
                      'Repeat rate (%)': 100 * (x.customer_id.value_counts() >= 2).mean(), 'On-time (%)': 100 * x.on_time.mean()})
for col, (k, v) in zip(st.columns(6), summary(f).items()):
    col.metric(k, f'{v:,.1f}' if ('%' in k or 'per order' in k) else f'{v:,.0f}')

default = 'store_id' if city != 'All cities' and store == 'All stores' else 'hr' if store != 'All stores' else 'city'
dims = {'City': 'city', 'Store': 'store_id', 'Hour': 'hr', 'Hour band': 'band', 'Week': 'week_no', 'Experiment group': 'grp', 'Night or day': 'period'}
by = dims[st.selectbox('Break down by', list(dims), index=list(dims.values()).index(default))]
table = pd.DataFrame({k: summary(g) for k, g in f.groupby(by)}).T
st.dataframe(table.round(1), width='stretch')

metric = st.selectbox('Weekly trend of', list(table.columns), index=3)
split = st.radio('Split lines by', ['period', 'grp', 'city'], horizontal=True,
                 format_func={'period': 'Night or day', 'grp': 'Experiment group', 'city': 'City'}.get)
trend = pd.DataFrame([{'week': wk, 'series': s, metric: summary(g)[metric]} for (wk, s), g in f.groupby(['week_no', split])])
st.plotly_chart(px.line(trend, x='week', y=metric, color='series', markers=True), width='stretch')
st.caption('Delivered orders, cleaned, IST. Margin = 22% × (GMV − discount) + delivery fee − rider − ₹7 packaging − night store cost. '
           'Store cost (₹2,300 per night store per night) is split over each store-week’s night orders, so filtered views show a pro-rata share. '
           'Repeat rate = customers with 2+ orders within the current selection.')
