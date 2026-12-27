from pathlib import Path
import sys
root = next(p for p in [Path.cwd(), *Path.cwd().parents] if (p/'database/tomato.duckdb').exists())
sys.path.insert(0,str(root/'.deps'))
import duckdb, numpy as np, pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from IPython.display import display, Image
out = root/'analysis/results'
out.mkdir(exist_ok=True)
db = duckdb.connect(str(root/'database/tomato.duckdb'), read_only=True)
def sql(q):
    return db.execute(q).fetchdf()
def save(df,name):
    df.to_csv(out/(name+'.csv'),index=False,float_format='%.8f')
def show(fig,name):
    fig.tight_layout()
    fig.savefig(out/(name+'.png'),dpi=155,bbox_inches='tight')
    plt.close(fig)
    display(Image(filename=str(out/(name+'.png')),width=900))
plt.rcParams.update({'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,
                     'axes.titlelocation':'left','axes.titleweight':'bold','font.size':10})
teal,red,blue = '#00796b','#ba442f','#365885'
#% Counting visits and deliveries | Study weeks start on Monday, April 6. Count sessions as visits. Since orders have no session ID, total each separately by city and date before calculating deliveries per session.
daily=sql("""
WITH traffic AS (SELECT city,date,sum(sessions) sessions FROM clean.sessions GROUP BY ALL)
SELECT city,date,1+(date-date '2026-04-06')//7 w,sessions,attempts,delivered AS orders,
 delivered_items_inr gmv,cancelled,payment_failed,rain_mm,is_festival::int festivals
FROM analysis.orders_city_day JOIN traffic USING(city,date)
JOIN clean.calendar USING(city,date) ORDER BY city,date""")
assert len(daily)==1638 and not daily.duplicated(['city','date']).any()
cols=['sessions','attempts','orders','gmv','cancelled','payment_failed','rain_mm','festivals']
weekly=daily.groupby(['city','w'])[cols].sum().reset_index()
active=sql("""select city,1+(order_ts::date-date '2026-04-06')//7 w,
 count(distinct restaurant_id) active from clean.orders where status='delivered' group by all""")
weekly=weekly.merge(active,validate='1:1')
assert len(weekly)==234
india=weekly.groupby('w').sum(numeric_only=True).reset_index().assign(city='India')
weekly=pd.concat([weekly,india],ignore_index=True)
weekly['conversion']=weekly.orders/weekly.sessions
weekly['aov']=weekly.gmv/weekly.orders
weekly['failure_rate']=weekly.payment_failed/weekly.attempts
weekly['cancel_rate']=weekly.cancelled/weekly.attempts
assert (weekly.attempts==weekly.orders+weekly.payment_failed+weekly.cancelled).all()
save(weekly,'weekly_performance')
#% What changed GMV? | Change traffic, conversion and basket size in all six possible orders. Average each factor’s contribution so the result does not depend on which factor changes first. This explains the arithmetic, not the cause.
from itertools import permutations
a,b=[weekly[weekly.w==i].set_index('city').drop(columns='w') for i in (20,21)]
bridge=pd.DataFrame(index=a.index)
bridge['change_inr']=b.gmv-a.gmv
bridge['change_pct']=100*bridge.change_inr/a.gmv
def decompose(x,y):
    ans=x*0.
    for path in permutations(x.columns):
        z=x.copy()
        for f in path:
            old=z.prod(axis=1)
            z[f]=y[f]
            ans[f]+=(z.prod(axis=1)-old)/6
    return ans
factors=['sessions','conversion','aov']
impact=decompose(a[factors],b[factors])
assert np.allclose(impact.sum(axis=1),bridge.change_inr)
bridge=bridge.join(impact.add_suffix('_effect_inr'))
result=a.add_suffix('_20').join(b.add_suffix('_21')).join(bridge).sort_values('change_inr')
assert result.drop('India').change_inr.sum()==result.loc['India','change_inr']
save(result.reset_index(),'week21_results')
display(result[['gmv_20','gmv_21',*bridge.columns]].round(2))
city=bridge.drop('India').change_inr.idxmin()
assert city=='Kolkata'
display(result.loc[city].to_frame())
k=weekly[weekly.city==city].set_index('w')
display(k.loc[19:26].round(4))
#% Why did conversion change? | Separate attempts per visit from cancellations and failed payments. These parts explain the conversion change. Adding them to conversion again would double-count the loss.
x,y=a.loc[city],b.loc[city]
weight=impact.loc[city,'conversion']/(y.conversion-x.conversion)
p,q=x.attempts/x.sessions,y.attempts/y.sessions
parts={'attempts per session':weight*(q-p)*(x.orders/x.attempts+y.orders/y.attempts)/2,
       'payment failure share':-weight*(p+q)/2*(y.failure_rate-x.failure_rate),
       'cancellation share':-weight*(p+q)/2*(y.cancel_rate-x.cancel_rate)}
assert np.isclose(sum(parts.values()),impact.loc[city,'conversion'])
print(parts)
save(pd.Series(parts,name='change_inr').rename_axis('component').reset_index(),'conversion_bridge')
#% Which groups lost sales? | Include groups with zero deliveries in either week. A single order can appear in the restaurant, cuisine and payment breakdowns, so do not add those totals together.
orders=sql("""SELECT o.restaurant_id,name,cuisine,order_ts::date AS day,
1+(order_ts::date-date '2026-04-06')//7 w,platform,app_version,payment_method,status,
if(status='delivered',items_value_inr,0) gmv,items_value_inr
FROM clean.orders o JOIN clean.restaurants USING(restaurant_id)
WHERE o.city='Kolkata' and order_ts::date between '2026-08-17' and '2026-09-06'""")
orders['failed']=orders.status.eq('payment_failed')
orders['delivered']=orders.status.eq('delivered')
orders['cancelled']=orders.status.eq('cancelled')
for w in [20,21,22]:
    assert orders[orders.w==w].gmv.sum()==k.loc[w,'gmv']
def segments(keys,label):
    frame=orders[orders.w<=21].groupby(keys+['w'])[['gmv','delivered','failed']].sum().unstack(fill_value=0)
    frame.columns=[f'{m}_{w}' for m,w in frame.columns]
    frame['delta']=frame.gmv_21-frame.gmv_20
    frame=frame.sort_values('delta').reset_index()
    assert frame.delta.sum()==bridge.loc[city,'change_inr']
    save(frame,label)
    display(frame.head(10))
    return frame
restaurants=segments(['restaurant_id','name'],'restaurant_changes')
print('Decliners, top five combined change',sum(restaurants.delta<0),restaurants.delta.head().sum())
segments(['cuisine'],'cuisine_changes')
segments(['platform'],'platform_changes')
segments(['payment_method'],'payment_changes')
#% Checking payment failures | Compare UPI with other methods, Android versions and cities. The release dates differ, so the comparison cannot prove that a version caused the failures.
def audit(keys):
    z=orders.groupby(keys).agg(attempts=('status','size'),failed=('failed','sum'),cancelled=('cancelled','sum'),gmv=('gmv','sum')).reset_index()
    z['failure_pct']=100*z.failed/z.attempts
    return z
versions=audit(['w','platform','app_version','payment_method'])
save(versions,'payment_diagnostics')
display(versions[(versions.platform=='android') & ((versions.payment_method=='UPI')|(versions.app_version=='7.4.0'))])
upi=orders[(orders.platform=='android')&(orders.payment_method=='UPI')]
day=upi.groupby(['day','app_version']).failed.agg(['sum','size','mean']).reset_index()
display(day)
display(sql("""SELECT city,app_version,count(*) n,countif(status='payment_failed') failures
FROM clean.orders WHERE order_ts::date between '2026-08-24' and '2026-08-30'
AND platform='android' AND payment_method='UPI' GROUP BY ALL ORDER BY city"""))
print('Restaurants with failed 7.4.0 UPI payments:',upi[(upi.app_version=='7.4.0')&upi.failed].restaurant_id.nunique())
print('Failed UPI item value on 7.4.0 (exposure only)',upi[(upi.app_version=='7.4.0')&upi.failed].items_value_inr.sum())
#% Charts | Show delivered item value in rupees and compare recovery with week 20.
fig,axs=plt.subplots(1,2,figsize=(11,4.4))
d=result.drop('India').change_inr/1000
axs[0].barh(d.index,d,color=[red if i<0 else teal for i in d])
axs[0].set(title='GMV change by city',xlabel='₹ thousands · week 21 less week 20')
v=impact.loc[city]/1000
axs[1].barh(['Traffic','Conversion','AOV'],v,color=[red if i<0 else teal for i in v])
axs[1].set(title='Kolkata · contributions to change',xlabel='₹ thousands')
for ax in axs:
    ax.axvline(0,color='#637080',lw=.8)
    ax.invert_yaxis()
    ax.bar_label(ax.containers[0],fmt='%.1f',padding=4)
    ax.margins(x=.21)
show(fig,'week21_bridge')
fig,axes=plt.subplots(1,2,figsize=(12,4))
rest=india.set_index('w').gmv-k.gmv
for s,label,color in [(k.gmv,'Kolkata',red),(rest,'Other eight cities',blue)]:
    axes[0].plot(s.loc[17:26]/s.loc[20]*100,'o-',label=label,color=color)
axes[0].set(title='Delivered GMV · week 20 = 100',xlabel='Study week')
axes[0].legend(frameon=False)
for version,color in zip(['7.3.5','7.4.0','7.4.1'],[blue,red,teal]):
    t=day[day.app_version==version]
    axes[1].scatter(t.day,100*t['mean'],color=color,label=version,s=35)
axes[1].set(title='Kolkata · Android UPI failure rate (%)',xlabel='2026 · daily observations')
axes[1].legend(frameon=False,loc='center left')
import matplotlib.dates as md
axes[1].xaxis.set_major_formatter(md.DateFormatter('%d %b'))
axes[1].xaxis.set_major_locator(md.DayLocator(interval=4))
show(fig,'payment_recovery')
#% Checking the totals | Recalculate the change directly from orders and sessions. Split shared effects equally between the factors involved and check the totals before rounding.
from fractions import Fraction as F
from itertools import combinations
import math
raw=sql("""WITH totals AS (
 SELECT city,study_week,sum(gmv_inr) gmv,countif(status='delivered') deliveries
 FROM mart.fct_order JOIN mart.dim_date USING(date) WHERE study_week in (20,21) GROUP BY ALL
), traffic AS (
 SELECT city,study_week,sum(sessions) visits FROM mart.fct_session JOIN mart.dim_date USING(date)
 WHERE study_week in (20,21) GROUP BY ALL)
SELECT * FROM totals JOIN traffic USING(city,study_week) ORDER BY study_week""")
for place in result.index:
    grouped=raw if place=='India' else raw[raw.city==place]
    def triple(row):
        v,n,g=map(int,(row.visits,row.deliveries,row.gmv))
        return [F(v),F(n,v),F(g,n)]
    u,v=map(triple,[r for _,r in grouped.groupby('study_week')[['gmv','deliveries','visits']].sum().iterrows()])
    exact=[F(0)]*3
    for size in (1,2,3):
        for S in combinations(range(3),size):
            term=math.prod(v[i]-u[i] if i in S else u[i] for i in range(3))
            for i in S: exact[i]+=term/size
    assert sum(exact)==math.prod(v)-math.prod(u)==int(result.loc[place,'change_inr'])
    assert np.allclose(list(map(float,exact)),impact.loc[place].values,rtol=0,atol=1e-6)
print('Exact reconciliation passed for all cities and India')
#% Comparing similar days | Use the six days when version 7.4.0 appeared and the same weekdays in nearby weeks. Treat Sunday separately because the version changed.
tx=sql("""select order_id,customer_id,restaurant_id,city,order_ts,order_ts::date day_,
 platform,app_version,payment_method,status,items_value_inr
 from clean.orders where order_ts::date between '2026-08-17' and '2026-09-06'""")
assert tx.order_id.is_unique
tx['failed']=tx.status.eq('payment_failed')
tx['success']=tx.status.eq('delivered')
tx['cancel']=tx.status.eq('cancelled')
local=tx.city.eq(city)
android=tx.platform.eq('android')
is_upi=tx.payment_method.eq('UPI')
version=tx.app_version.eq('7.4.0')
start,finish=tx.loc[local & android & version,'day_'].agg(['min','max'])
during=tx.day_.between(start,finish)
affected=local & android & is_upi & version & during
cohorts={'incident':affected,'same days 7.3.5':during & local & android & is_upi & tx.app_version.eq('7.3.5'),
 '7.4.1 Sunday':local & android & is_upi & tx.app_version.eq('7.4.1'),
 'other methods 7.4.0':during & local & version & ~is_upi,
 'other cities Android UPI':during & ~local & android & is_upi}
for platform in ['ios','web']:
    cohorts[platform+' UPI']=during & local & is_upi & tx.platform.eq(platform)
for offset,label in [(-7,'previous weekdays'),(7,'following weekdays')]:
    cohorts[label]=local & android & is_upi & (tx.day_-pd.Timedelta(days=offset)).between(start,finish)
stats=[]
for label,mask in cohorts.items():
    h=tx[mask]
    stats.append([label,len(h),h.failed.sum(),h.cancel.sum(),h.success.sum(),h.failed.mean(),h.success.sum()/(~h.failed).sum()])
co=pd.DataFrame(stats,columns=['cohort','attempts','failures','cancelled','delivered','failure_rate','delivery_if_paid']).set_index('cohort')
print(co.to_string())
save(co.reset_index(),'payment_comparisons')
timeline=tx[local & android & is_upi].groupby(['day_','app_version']).agg(attempts=('status','size'),failed=('failed','sum'),rate=('failed','mean')).reset_index()
save(timeline,'incident_timeline')
#% How many orders might have been recovered? | Group repeated failures by customer and restaurant within 24 hours. Exclude groups followed by a delivery at the same restaurant within 24 hours of any failure. This may exclude an unrelated purchase. Skip attempts without a customer ID.
bad=tx.loc[affected & tx.failed].sort_values('order_ts')
known=bad.dropna(subset=['customer_id']).copy()
keys=['customer_id','restaurant_id']
known['episode']=(known.groupby(keys).order_ts.diff().gt(pd.Timedelta(hours=24))).groupby([known[k] for k in keys]).cumsum()
ep=keys+['episode']
pairs=known.merge(tx.loc[tx.success,keys+['order_ts']],on=keys,suffixes=('','_next'))
gap=pairs.order_ts_next-pairs.order_ts
retry=pairs[gap.between(pd.Timedelta(0),pd.Timedelta(hours=24))][ep].drop_duplicates()
episodes=known.drop_duplicates(ep)
eligible=episodes.merge(retry,how='left',on=ep,indicator=True).query("_merge=='left_only'")
print('Missing, repeat failures, later delivery, eligible episodes, eligible item value',len(bad)-len(known),len(known)-len(episodes),len(retry),len(eligible),eligible.items_value_inr.sum())
scenario=[]
for label in ['previous weekdays','same days 7.3.5','following weekdays','other cities Android UPI','7.4.1 Sunday']:
    rate=co.loc[label,'failure_rate']
    excess=max(0,len(bad)-affected.sum()*rate)
    survive=co.loc[label,'delivery_if_paid']
    for retained in [.5,.75,1.]:
        prob=excess/len(bad)*survive*retained
        scenario.append([label,rate,excess,survive,retained,len(eligible),prob*len(eligible),prob*eligible.items_value_inr.sum()])
sc=pd.DataFrame(scenario,columns=['baseline','failure_rate','excess_failures','delivery_if_paid','unreplaced_share','eligible_episodes','additional_deliveries','recoverable_inr'])
assert sc.additional_deliveries.max()<=len(eligible) and sc.recoverable_inr.max()<=bad.items_value_inr.sum()
save(sc,'payment_incident_results')
print(sc.round(4).to_string(index=False))
#% Incident timeline | Compare daily failure rates by version with the city’s GMV change. A missing date means there were no observations for that version.
charts=root/'reports/charts'
charts.mkdir(parents=True,exist_ok=True)
fig,(l,r)=plt.subplots(1,2,figsize=(11,4.4),gridspec_kw={'width_ratios':[1.55,1]})
for ver,color in [('7.3.5',blue),('7.4.0',red),('7.4.1',teal)]:
    h=timeline[timeline.app_version==ver]
    l.plot(h.day_,100*h.rate,'o',color=color,label=ver,ms=5)
l.axvspan(start-pd.Timedelta(hours=12),finish+pd.Timedelta(hours=12),color=red,alpha=.08)
l.set_title('Android UPI failures by version (%)')
l.set_ylim(-3,77)
l.set_xticks(pd.date_range('2026-08-17','2026-09-06',freq='4D'))
l.xaxis.set_major_formatter(md.DateFormatter('%d %b'))
l.legend(frameon=False,ncol=3,loc='center left',fontsize=9)
l.grid(axis='y',alpha=.15)
bars=r.barh(['Traffic','Conversion','AOV'],impact.loc[city]/1000,color=[blue,red,blue],height=.52)
r.bar_label(bars,fmt='%.1f',padding=4)
r.set_xlim(-435,0)
r.invert_yaxis()
r.set_title('GMV change (thousand INR)')
r.set_xlabel('Aug 24–30 vs Aug 17–23')
fig.suptitle('Kolkata   /   Payment failures and the week 21 decline',weight='bold',fontsize=15)
fig.tight_layout(pad=1.6)
for ext in ['png','svg']:
    fig.savefig(charts/f'payment_incident.{ext}',dpi=260,bbox_inches='tight')
plt.close(fig)
display(Image(filename=str(charts/'payment_incident.png'),width=920))
db.close()
