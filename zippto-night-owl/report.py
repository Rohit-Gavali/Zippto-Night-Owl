"""Builds report.pdf. Run after build.py and experiment.py."""
import re, duckdb, pathlib, pandas as pd, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from reportlab.platypus import *; from reportlab.lib import colors; from reportlab.lib.styles import getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics; from reportlab.pdfbase.ttfonts import TTFont
D='/usr/share/fonts/truetype/dejavu/'
pdfmetrics.registerFont(TTFont('F',D+'DejaVuSans.ttf')); pdfmetrics.registerFont(TTFont('FB',D+'DejaVuSans-Bold.ttf'))
pdfmetrics.registerFontFamily('F',normal='F',bold='FB')
S=getSampleStyleSheet()
for n in S.byName.values():
    if hasattr(n,'fontName'): n.fontName='FB' if n.name.startswith(('Head','Title')) else 'F'
B=S['BodyText']; B.fontSize=9; B.leading=12.5
story=[]
H=lambda t,l=2: story.append(Paragraph(t,S[f'Heading{l}']))
P=lambda t: story.append(Paragraph(t,B))
def T(rows,widths=None):
    c=B.clone('c',fontSize=7.5,leading=9.5)
    t=Table([[Paragraph(str(x),c) for x in r] for r in rows],colWidths=widths,repeatRows=1,hAlign='LEFT')
    t.setStyle(TableStyle([('GRID',(0,0),(-1,-1),.3,colors.lightgrey),('BACKGROUND',(0,0),(-1,0),colors.HexColor('#E8E6F5')),('VALIGN',(0,0),(-1,-1),'TOP')]))
    story.extend([t,Spacer(1,7)])

H('CFO memo: Zippto Night Owl',1)
P('<b>Decision: keep night delivery only on conditions. End the free-delivery waiver now. Keep Bengaluru and Mumbai nights. In Gurugram and Hyderabad, run 2 night stores instead of 4 for 4 weeks, and close nights there if margin per night order is still negative.</b>')
H('Evidence')
P('<b>1. Nights lose money today, because of the store cost.</b> Since 28 September each night order made ₹-21.52 (day: ₹+97.17), about ₹6.3 lakh lost in 8 weeks, or about ₹41 lakh a year at that rate. Before the ₹2,300 store-night cost, a night order makes ₹+48.71; that cost is ₹70.23 per order. By city: Hyderabad ₹-52.14, Gurugram ₹-50.65, Mumbai ₹-9.41, Bengaluru ₹-1.77.')
P('<b>2. The waiver does not pay for itself.</b> It raised night orders 14.9% (95% CI 10.0 to 19.7), but cut night margin per assigned user by ₹12.48 (CI 10.8 to 14.2) and total margin, day and night, by ₹7.47 (CI 1.2 to 13.8) over 8 weeks.')
P('<b>3. It did not build a habit.</b> The order lift fell from 37% in week 1 to 0% in week 8. The share of users who tried night delivery did not move significantly (21.5% vs 21.2%), nor did day orders. Night users do return (85.7% ordered twice or more), but the experiment does not credit the waiver with that.')
H('What it should be worth')
P('If everyone behaved like the fee-paying group, night margin would be about ₹-13.5 per order overall: Bengaluru ₹+7.9, Mumbai about ₹-0.7 (break-even). So ending the waiver alone is not enough. With 2 stores and all demand retained, Gurugram and Hyderabad would turn slightly positive (roughly ₹+7 to ₹+9); they need to keep roughly 85 to 90% of orders to break even.')
H('Risks')
P('• Store consolidation is an untested assumption: longer rides may lose orders and worsen delivery times. Night already meets 10 minutes only 28% of the time (day 67%); its 80% on-time figure uses a looser 15-minute promise.<br/>• Refunds run higher at night (2.72% vs 1.81% of GMV). The cost sheet definition of margin leaves them out; deducting them makes night ₹-34.44 per order.<br/>• Evidence is one 8-week launch period. Results depend on the 22% goods margin and a fixed store cost.<br/>• A fee above ₹25 (all-city break-even is about ₹38 at unchanged demand) was never tested.')
P('<b>Review after 4 weeks:</b> margin per night order by city, orders retained in the two consolidated cities, delivery minutes and refund rate.')
story.append(PageBreak())

H('Methodology',1)
P('Data was cleaned in PostgreSQL (sql/postgres): timestamps to IST, one row per order_id and status, test orders removed, city from the store master, refunds netted to their original order. Night is 00:00 to 04:00 IST; since launch is from 28 September 2026. Margin per order = 22% of (GMV minus discount) plus delivery fee, minus rider cost by hour, ₹7 packaging and the night store cost. The experiment compares all assigned users (intention to treat) with 95% confidence intervals.')
H('1. Data quality',1)
T([['Issue','Rows affected','Fix'],
 ['Duplicate rows (same order_id and status). Only 1,133 are byte-identical, so a plain drop_duplicates misses 2,569. Includes 123 refund and 17 test duplicates','3,702','Keep one per order_id + status, after IST conversion'],
 ['UTC timestamps (legacy_pos, ending in Z) mixed with IST (app)','102,224 raw rows','Add 5h30m'],
 ['City spellings (Bombay, BLR, Gurgaon, Hyd, case, trailing spaces)','102,359 raw rows','Take city from the store master'],
 ['Test orders (is_test, customer C_TEST_QA, ₹1)','917 raw, 900 after dedupe','Exclude'],
 ['Refunds as negative rows (order_id ends -R), stamped 6h after the order','10,005 after dedupe','Net against the original order and its time'],
 ['Cancelled orders','8,661 non-test','Exclude']],[260,90,170])
P('Counts: 340,249 raw → 336,547 after dedupe → 335,647 after removing tests → <b>316,981 delivered</b> (less 8,661 cancelled and 10,005 refund rows). Checks: both copies of each duplicate give the same IST time, and every refund matches a delivered order. Without the UTC fix, the night count since launch would be badly wrong (23,876 in a quick unconverted count, against 29,343).')

H('2. Unit economics since launch',1)
o=pd.read_parquet('data/orders.parquet'); o=o[o.since_launch].copy(); sn=pd.read_parquet('data/store_nights.parquet')
o['band']=pd.cut(o.hr,[-1,3,11,16,20,23],labels=['00–04','06–12','12–17','17–21','21–24'])
per=sn.groupby('city').store_cost.sum()/o[o.period=='night'].groupby('city').size()
o['store']=o.city.map(per).where(o.period=='night',0).astype(float)
o['cm']=o.net_revenue-o.rider_cost-o.packaging-o.store
cols={'gmv':'GMV','discount':'Discount','net_revenue':'Net revenue','rider_cost':'Rider','packaging':'Packaging','store':'Store','cm':'Margin'}
def table(key,label):
    g=o.groupby(key,observed=True)[list(cols)].mean()
    T([[label]+list(cols.values())]+[[i]+[f'{v:,.1f}' for v in r] for i,r in g.iterrows()])
P('₹ per order. Net revenue = 22% × (GMV − discount) + delivery fee.'); table('period','Period'); table('band','Hour band')
x=o.pivot_table(index='city',columns='band',values='cm',observed=True)
P('Margin per order by city and hour band:'); T([['City']+list(x.columns)]+[[i]+[f'{v:,.1f}' for v in r] for i,r in x.iterrows()])
P('<b>Are night orders margin-positive? No.</b> They cover rider and packaging but not the night store cost. There were no empty store-nights in the data (896 store-nights, all with orders); the calculation includes every store-night regardless.')

H('3. The 12 questions',1)
T([['#','Answer'],
 [1,'316,981 delivered orders'],[2,'Net GMV: Bengaluru ₹3,21,23,772; Mumbai ₹2,91,64,027; Gurugram ₹1,70,17,373; Hyderabad ₹1,68,15,853'],
 [3,'16.89% night'],[4,'AOV: night ₹475.08, day ₹575.30'],[5,'On-time: night 80.31% (15 min promise), day 66.58% (10 min)'],
 [6,'Margin per order: night ₹-21.52, day ₹97.17'],[7,'Hyderabad (₹-52.14)'],[8,'85.72%'],[9,'Refund rate: night 2.719%, day 1.810%'],
 [10,'3,702'],[11,'102,224'],[12,'Free 0.7467, control 0.6501, lift 14.85%']],[25,495])
P('Queries (PostgreSQL; they run on the tables built by sql/postgres/01_load_clean.sql):')
code=S['Code'].clone('q',fontName='F',fontSize=6.5,leading=8,leftIndent=0)
import textwrap
for block in re.split(r'^-- (?=Q\d)',pathlib.Path('sql/postgres/02_questions.sql').read_text(),flags=re.M)[1:]:
    title,sql=block.split('\n',1)
    wrapped='\n'.join(l for line in sql.strip().split('\n') for l in textwrap.wrap(line,115,subsequent_indent='  '))
    story.append(KeepTogether([Paragraph(title,S['Heading4']),Preformatted(wrapped,code)]))

H('4. Experiment readout: free delivery vs control',1)
P('21,098 free vs 20,902 control users; sample ratio test p = 0.34. City mix (p = 0.49), pre-launch orders (p = 0.83) and pre-launch spend (p = 0.53) are balanced. Tenure differs slightly (control 3 days older, p = 0.009); adjusting for tenure and pre-launch orders leaves results essentially unchanged. Fees were applied as designed: night ₹0 vs ₹25, day ₹15 in both.')
T([['Per assigned user unless stated','Free','Control','Difference (95% CI)','p'],
 ['Night conversion (share with 1+ night order)','21.53%','21.18%','+0.35 pp (-0.43 to 1.14)','0.38'],
 ['Night orders (frequency)','0.747','0.650','+0.097 (0.067 to 0.126)','<0.001'],
 ['Day orders','3.454','3.421','+0.033 (-0.026 to 0.091)','0.28'],
 ['Night AOV, per order','₹475.54','₹474.54','+0.99 (-4.21 to 6.19)','0.71'],
 ['Night margin before store cost, per order','₹37.26','₹61.99','-24.73 (-25.87 to -23.59)','<0.001'],
 ['Night margin before store cost','₹27.82','₹40.30','-12.48 (-14.16 to -10.80)','<0.001'],
 ['Total margin before store cost','₹364.37','₹371.84','-7.47 (-13.77 to -1.16)','0.02'],
 ['Total margin after refunds','₹318.89','₹327.66','-8.77 (-15.02 to -2.53)','0.006']],[190,55,55,160,45])
P('Store cost is excluded here because it does not change with a user’s group. AOV and per-order intervals are clustered by user.')
b=o[o.period=='night']; wk=(b.ts-pd.Timestamp('2026-09-28')).dt.days//7+1
n=pd.read_csv('data/experiment_assignment.csv').experiment_group.value_counts()
w=b.groupby([wk,'grp']).size().unstack()/n
ax=w.plot(figsize=(6.5,2.4),marker='o'); ax.set_xlabel('Week since launch'); ax.set_ylabel('Night orders per user'); ax.legend(title=None); plt.tight_layout(); plt.savefig('outputs/novelty.png',dpi=160)
story.append(Image('outputs/novelty.png',width=470,height=174))
P('<b>Novelty effect: yes.</b> Weekly lift: 36.6, 27.2, 12.0, 14.4, 10.2, 12.5, 7.5, 0.0%. The gap shrinks by 0.0034 orders per user per week each week (95% CI 0.0025 to 0.0043). The 8-week average of 14.9% overstates what to expect from here.')
P('<b>Could this be wrong?</b> Both groups share stores and riders, so one may affect the other. Week 8 alone is noisy (its interval is about ±8% of the control rate), so a small lasting lift cannot be ruled out. The city cuts (lift 10 to 22%) are exploratory and not corrected for multiple tests.')

H('5. Bonus analyses',1)
P('<b>Do night users order more by day?</b> No meaningful difference. Day orders per user, 8 weeks before vs after launch: night users 3.454 → 3.439, others 3.399 → 3.437. This comparison is observational; the randomised comparison above also shows no significant change in day orders.')
P('<b>4-week night forecast</b> (same-weekday mean of the last 4 weeks): about 1,210 orders a week in Bengaluru, 1,105 Mumbai, 645 Gurugram, 610 Hyderabad, assuming current waiver and store setup. Backtest error on the last 14 days was 7.9% (WAPE), no better than repeating the previous week (7.6%), so treat it as a flat run-rate. Daily values: outputs/night_forecast_4w.csv.')

H('6. Dashboard',1)
P('Streamlit app (app.py; a Power BI build kit is in powerbi/): orders, GMV, AOV, margin per order, repeat rate and on-time %, filtered by city, hour band, week and experiment group, with drill-down from city to store to hour. Night store cost is allocated by store-week, so filtered views show a pro-rata share.')

H('7. AI judgment',1)
P('<b>Where AI helped:</b> Claude profiled the data and wrote the SQL pipelines (PostgreSQL and DuckDB), the validation notebook, the experiment analysis, the dashboard and the draft of this report.')
P('<b>How it was checked:</b> row counts reconcile from raw to clean; duplicate copies were compared after timezone conversion; refunds were matched to their orders; dashboard headline figures were compared with the SQL answers; the experiment was re-estimated with covariate adjustment. The 12 answers agree across PostgreSQL, DuckDB and an independent pandas rebuild of the cleaning. These checks were run by the AI.')
P('<b>Where AI was wrong:</b> its first night forecast (linear trend × weekday) lost to simply repeating last week (8.4% vs 7.6% error) and projected a decline, so it was replaced. It also typed cost constants as decimals, which crashed the analysis script until cast to floating point.')
SimpleDocTemplate('report.pdf',leftMargin=38,rightMargin=38,topMargin=34,bottomMargin=34).build(story)
