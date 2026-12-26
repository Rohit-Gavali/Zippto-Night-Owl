"""Experiment readout + bonus analyses. Run after build.py."""
import pathlib
import pandas as pd, numpy as np
from scipy import stats
o = pd.read_parquet('data/orders.parquet')
u = pd.read_csv('data/experiment_assignment.csv').merge(pd.read_csv('data/customers.csv'), on='customer_id')
o['cm'] = o.net_revenue - o.rider_cost - o.packaging          # variable margin (store cost is fixed)
o['cm_ref'] = o.cm - o.refunded
post, pre = o[o.since_launch], o[~o.since_launch]
def per_user(df, col=None):
    g = df.groupby('customer_id'); s = g.size() if col is None else g[col].sum()
    return u.customer_id.map(s).fillna(0).values
night = post[post.period == 'night']
m = {'night_orders': per_user(night), 'day_orders': per_user(post[post.period == 'day']), 'all_orders': per_user(post),
     'night_gmv': per_user(night, 'gmv'), 'night_cm': per_user(night, 'cm'), 'all_cm': per_user(post, 'cm'),
     'all_cm_after_refunds': per_user(post, 'cm_ref'), 'pre_orders': per_user(pre), 'pre_gmv': per_user(pre, 'gmv')}
m['night_conversion'] = (m['night_orders'] > 0).astype(float)
t = (u.experiment_group == 'free_delivery').values

def row(name, a, b):                      # a=free, b=control; 95% CI on difference, Welch p
    d = a.mean() - b.mean(); se = np.sqrt(a.var(ddof=1)/len(a) + b.var(ddof=1)/len(b))
    return [name, a.mean(), b.mean(), d, d-1.96*se, d+1.96*se, 100*d/abs(b.mean()), stats.ttest_ind(a, b, equal_var=False).pvalue]
def ratio(name, num, den):                # per-order metrics, clustered by user (delta method)
    r = []
    for g in (t, ~t):
        x, y = num[g], den[g]; R = x.sum()/y.sum()
        r.append((R, np.var(x - R*y, ddof=1)/(len(x)*y.mean()**2)))
    d = r[0][0]-r[1][0]; se = np.sqrt(r[0][1]+r[1][1])
    return [name, r[0][0], r[1][0], d, d-1.96*se, d+1.96*se, 100*d/r[1][0], 2*stats.norm.sf(abs(d/se))]
cols = ['metric','free','control','diff','ci_low','ci_high','lift_pct','p']
show = lambda title, rows: (print(f'\n### {title}'), print(pd.DataFrame(rows, columns=cols).round(4).to_string(index=False)))

print('users free/control', t.sum(), (~t).sum(), ' SRM p =', round(stats.chisquare([t.sum(), (~t).sum()]).pvalue, 3))
show('Balance before launch', [row(k, m[k][t], m[k][~t]) for k in ['pre_orders','pre_gmv']] +
     [row('tenure_days', *(lambda d: (d[t], d[~t]))((pd.Timestamp('2026-09-28')-pd.to_datetime(u.signup_date)).dt.days.values))])
print('city balance chi2 p =', round(stats.chi2_contingency(pd.crosstab(u.city, u.experiment_group)).pvalue, 3))
show('Effect per assigned user, 8 weeks', [row(k, m[k][t], m[k][~t]) for k in
     ['night_conversion','night_orders','day_orders','all_orders','night_cm','all_cm','all_cm_after_refunds']])
show('Per order', [ratio('night_aov', m['night_gmv'], m['night_orders']), ratio('night_cm_per_order', m['night_cm'], m['night_orders'])])
a, b = m['night_orders'][t], m['night_orders'][~t]
R = a.mean()/b.mean(); se = R*np.sqrt(a.var()/len(a)/a.mean()**2 + b.var()/len(b)/b.mean()**2)
print(f'\nQ12 lift {100*(R-1):.2f}%  95% CI [{100*(R-1-1.96*se):.2f}, {100*(R-1+1.96*se):.2f}]')

wk = ((night.ts - pd.Timestamp('2026-09-28')).dt.days // 7 + 1)
rows = []
for w in range(1, 9):
    x = per_user(night[wk == w]); rows.append(row(f'week {w}', x[t], x[~t]))
show('Novelty: night orders per user by week', rows)
# slope of each user's weekly orders (user-level, so correlation between weeks is handled)
c = np.arange(1, 9) - 4.5
W = np.array([per_user(night[wk == w]) for w in range(1, 9)]); slope = c @ W / (c**2).sum()
show('Weekly trend in the effect (orders/user/week per week)', [row('slope', slope[t], slope[~t])])

print('\n### City cut: night orders per user')
show('by city', [row(city, m['night_orders'][t & (u.city == city).values], m['night_orders'][~t & (u.city == city).values]) for city in sorted(u.city.unique())])

# Bonus 1: do night users also order more by day? (difference-in-differences, observational)
adopt = m['night_orders'] > 0
pre_day = per_user(pre[pre.period == 'day'])
for name, g in [('night users', adopt), ('others', ~adopt)]:
    print(f'{name}: day orders/user pre {pre_day[g].mean():.3f}  post {m["day_orders"][g].mean():.3f}  change {(m["day_orders"][g]-pre_day[g]).mean():+.3f}')

# Robustness: regression-adjust for pre-period orders and tenure
tenure = (pd.Timestamp('2026-09-28')-pd.to_datetime(u.signup_date)).dt.days.values
X = np.column_stack([m['pre_orders'], tenure]); X = X - X.mean(0)
print('\n### Adjusted for pre-period orders and tenure')
for k in ['night_orders','night_cm','all_cm']:
    y = m[k]; adj = y - X @ np.linalg.lstsq(X, y - y.mean(), rcond=None)[0]
    print(pd.DataFrame([row(k, adj[t], adj[~t])], columns=cols).round(4).to_string(index=False))

# Scenarios: night margin if every user paid the fee (control behaviour)
sn = pd.read_parquet('data/store_nights.parquet')
print('\n### Night margin per order if everyone behaved like control')
for c in ['All'] + sorted(u.city.unique()):
    in_c = np.ones(len(u), bool) if c == 'All' else (u.city == c).values
    n = m['night_orders'][~t & in_c].mean() * in_c.sum()
    var = m['night_cm'][~t & in_c].sum() / m['night_orders'][~t & in_c].sum()
    cost = sn.store_cost[(sn.city == c) | (c == 'All')].sum()
    print(f'{c}: orders/store-night {n/(cost/2300):.1f}  CM/order {var-cost/n:+.1f}  break-even fee {25+cost/n-var:.0f}  stores/city cut needed {100*(1-n*var/cost):.0f}%')

# Bonus 2: 4-week night forecast = mean of same weekday over the trailing 4 weeks
d = night.groupby(['city', night.ts.dt.normalize()]).size().unstack(0).sort_index()
def forecast(train, h):
    base = train.iloc[-28:].groupby(train.index[-28:].dayofweek).mean()
    idx = pd.date_range(train.index[-1] + pd.Timedelta(days=1), periods=h)
    return pd.DataFrame(base.loc[idx.dayofweek].values, index=idx, columns=train.columns)
err = lambda p, a: 100*np.abs(p.values-a.values).sum()/a.values.sum()
test = d.iloc[-14:]
print(f"\nForecast backtest, last 14 days, WAPE {err(forecast(d.iloc[:-14], 14), test):.1f}%")
fc = forecast(d, 28).round(0); fc.index.name = 'date'; fc.to_csv('outputs/night_forecast_4w.csv')
print('forecast orders per week by city'); print(fc.iloc[:7].sum().to_string())

# table for the Power BI experiment page
rows = [row(k, m[k][t], m[k][~t]) for k in ['night_conversion','night_orders','day_orders','night_cm','all_cm','all_cm_after_refunds']]
rows += [ratio('night_aov', m['night_gmv'], m['night_orders']), ratio('night_cm_per_order', m['night_cm'], m['night_orders'])]
pathlib.Path('powerbi').mkdir(exist_ok=True)
pd.DataFrame(rows, columns=cols).round(4).to_csv('powerbi/experiment_results.csv', index=False)
