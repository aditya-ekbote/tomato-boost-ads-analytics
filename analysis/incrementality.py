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
#% Who had access to Boost? | Restaurants chose whether to advertise. Include every restaurant in each city to capture orders that may have moved between them. Count an ad as active if it received impressions or clicks. Dates use IST.
roster=sql("""
WITH ads AS (
 SELECT restaurant_id,min(date) first_ad,
        bool_or(date between '2026-06-01' and '2026-07-19') ran_in_test
 FROM analysis.campaign_day WHERE impressions>0 OR clicks>0 GROUP BY 1
), obs AS (
 SELECT restaurant_id,count(distinct (order_ts::date-date '2026-04-06')//7) weeks_present,
        count(*) filter(where order_ts::date<'2026-05-25') pre_attempts,
        count(*) filter(where order_ts::date between '2026-06-01' and '2026-07-19') post_attempts
 FROM clean.orders GROUP BY 1
)
SELECT r.city,launch_date,restaurant_id,name,cuisine,rating,avg_item_price,first_ad,
       first_ad is not null ran_ever,coalesce(ran_in_test,false) ran_in_test,
       weeks_present,pre_attempts,post_attempts
FROM clean.restaurants r JOIN clean.cities USING(city)
LEFT JOIN ads USING(restaurant_id) LEFT JOIN obs USING(restaurant_id)
ORDER BY city,restaurant_id""")
save(roster,'restaurant_groups')
assert roster.restaurant_id.nunique()==1080 and (roster[['pre_attempts','post_attempts']].fillna(0)>0).all().all()
roll=roster.groupby(['launch_date','city']).agg(first_ad=('first_ad','min'),eligible=('restaurant_id','size'),
    ran=('ran_ever','sum'),test_users=('ran_in_test','sum'),partial_weeks=('weeks_present',lambda x:(x<26).sum())).reset_index()
roll['never']=roll.eligible-roll.ran
roll['test_nonusers']=roll.eligible-roll.test_users
roll['weeks_before']=(roll.launch_date-pd.Timestamp('2026-04-06')).dt.days//7
roll['weeks_after']=26-roll.weeks_before
save(roll,'rollout')
display(roll)
display(roster.groupby('launch_date')[['rating','avg_item_price']].mean())
#% Which weeks can we compare? | Compare April 6 to May 24 with June 1 to July 19. Ads appeared early in weeks 8 and 16, so leave them out. Each city has 120 restaurants. A delivery shows activity, but a week without deliveries cannot prove a closure.
panel=sql("""
WITH daily AS (
 SELECT city,date,delivered,delivered_items_inr,rain_mm,is_festival,sessions
 FROM analysis.orders_city_day JOIN clean.calendar USING(city,date)
 JOIN (SELECT city,date,sum(sessions) sessions FROM clean.sessions GROUP BY ALL) USING(city,date)
), active AS (
 SELECT city,1+(order_ts::date-date '2026-04-06')//7 w,count(distinct restaurant_id) active
 FROM clean.orders WHERE status='delivered' GROUP BY ALL
), weekly AS (
 SELECT city,1+(date-date '2026-04-06')//7 w,count(*) AS days,
 sum(delivered) orders,sum(delivered_items_inr) gmv,sum(rain_mm) rain,
 sum(is_festival::int) festivals,sum(sessions) sessions FROM daily GROUP BY ALL
)
SELECT *,gmv/orders aov,launch_date=date '2026-06-01' early
FROM weekly JOIN active USING(city,w) JOIN clean.cities USING(city) ORDER BY city,w""")
assert len(panel)==234 and panel.days.eq(7).all() and roll.eligible.eq(120).all()
save(panel,'city_weeks')
metrics=['orders','gmv','aov','active','rain','festivals','sessions']
def period(start,end):
    return panel[panel.w.between(start,end)].groupby(['early','city'])[metrics].mean()
pre,post=period(1,7),period(9,15)
levels=pd.concat({'before':pre.groupby(level=0).mean(),'after':post.groupby(level=0).mean(),
                  'change':(post-pre).groupby(level=0).mean()},names=['period']).reset_index()
save(levels,'group_comparison')
display(levels.round(3))
display((post-pre).round(2))
display(sql("select city,date,festival_name from clean.calendar where is_festival and date<'2026-07-20' order by date"))
#% Estimating the change from Boost | Subtract the later cities’ average weekly change from the early cities’ change. Multiply the order and GMV differences by four cities and seven weeks. For incremental ROAS, divide the extra GMV by spend in those same cities and weeks. Compare with attributed sales over the same period.
from scipy.stats import t
spend=sql("""select sum(cost_inr) paid from clean.ad_clicks join clean.restaurants using(restaurant_id)
join clean.cities using(city) where launch_date='2026-06-01' and click_ts::date between '2026-06-01' and '2026-07-19'""").paid.iloc[0]
assert sql("select count(*) n from analysis.campaign_day where date<'2026-05-25' or (date between '2026-06-01' and '2026-07-19' and not post_launch)").n.iloc[0]==0
q=(root/'sql/questions/q06_sales_roas.sql').read_text()
full=sql(q)
matched=sql(q.split(', totals AS')[0]+"""
SELECT sum(items_value_inr) attributed FROM credited JOIN clean.ad_clicks USING(click_id)
JOIN clean.restaurants USING(restaurant_id) JOIN clean.cities USING(city)
WHERE launch_date='2026-06-01' and click_ts::date between '2026-06-01' and '2026-07-19'""").attributed.iloc[0]
print('Spend, matched attribution, matched ratio:',spend,matched,matched/spend)
display(full)
#% How uncertain are the estimates? | Use one change per city because weeks in the same city are related. Welch intervals allow different amounts of variation in each group. They assume independent cities and fixed spend. Nine cities give limited precision, and the intervals cannot correct for different underlying trends.
def estimate(series):
    e,l=series.loc[True],series.loc[False]
    v,u=e.var()/len(e),l.var()/len(l)
    df=(v+u)**2/(v*v/(len(e)-1)+u*u/(len(l)-1)) if v+u else 1
    margin=t.ppf(.975,df)*np.sqrt(v+u)
    d=e.mean()-l.mean()
    return np.array([d,d-margin,d+margin])
diff=post-pre
est={m+'_per_city_week':estimate(diff[m]) for m in metrics}
est['additional_orders']=28*est['orders_per_city_week']
est['additional_gmv_inr']=28*est['gmv_per_city_week']
est['incremental_roas']=est['additional_gmv_inr']/spend
est['claim_minus_estimate']=3-est['incremental_roas'][[0,2,1]]
for key,val in dict(spend_inr=spend,sales_claim=3,matched_attributed_gmv=matched,
                     matched_attributed_roas=matched/spend,full_attributed_roas=full.attributed_roas.iloc[0]).items():
    est[key]=[val,np.nan,np.nan]
results=pd.DataFrame.from_dict(est,orient='index',columns=['estimate','low95','high95']).rename_axis('measure').reset_index()
save(results,'incrementality_results')
display(results.round(4))
#% Were the groups already changing differently? | Compare trends before launch and repeat the calculation using an earlier date when neither group had Boost. Also check shorter periods, percentage growth and the effect of leaving out each city.
slopes=panel[panel.w<=7].groupby(['early','city'])[['w','orders','gmv']].apply(lambda x:pd.Series({m:np.polyfit(x.w,x[m],1)[0] for m in ['orders','gmv']}))
display(slopes.groupby(level=0).mean())
for m in ['orders','gmv']:
    print(m,'slope difference and 95% bounds',estimate(slopes[m]),'placebo',estimate((period(5,7)-period(1,3))[m]))
    print('Proportional alternative',28*(post.loc[True,m].mean()-pre.loc[True,m].mean()*post.loc[False,m].mean()/pre.loc[False,m].mean()))
loo={city:estimate(diff.gmv.drop(city,level='city'))[0]*28/spend for city in roll.city}
print('Leave-one-out ratios at fixed average spend',loo)
print('Last 4 pre vs first 4 post, weekly GMV difference',estimate((period(9,12)-period(4,7)).gmv))
fig,axes=plt.subplots(1,2,figsize=(11,4))
for ax,m,title in zip(axes,['gmv','orders'],['GMV per city (₹ million)','Delivered orders per city']):
    for g,color,label in [(True,teal,'Early'),(False,blue,'Later')]:
        s=panel[(panel.early==g)&(panel.w<=16)].groupby('w')[m].mean()
        ax.plot(s.index,s/(1e6 if m=='gmv' else 1),marker='o',ms=4,color=color,label=label)
    ax.axvspan(8.5,15.5,color=teal,alpha=.08)
    ax.axvline(8.5,color='gray',ls='--')
    ax.set(title=title,xlabel='Study week · shaded = test window',xticks=[1,4,7,9,12,15])
    ax.legend(frameon=False)
show(fig,'rollout_trends')
#% What if the earlier trend continued? | Remove the festival week from both groups, then test what happens if the earlier trend continues for eight weeks. Seven baseline weeks are too few to know whether it would have continued.
adjusted=est['gmv_per_city_week'][0]-8*estimate(slopes.gmv)[0]
print('Extrapolated trend, implied ROAS',28*adjusted/spend)
no_festival=panel[panel.w.between(9,15)&(panel.w!=12)].groupby(['early','city']).gmv.mean()
print('Excluding week 12, difference per city-week',estimate(no_festival-pre.gmv))
print('Restaurant-weeks missing an attempt outside test periods')
display(sql("""select restaurant_id,w from clean.restaurants cross join range(1,27) weeks(w)
anti join (select distinct restaurant_id,1+(order_ts::date-date '2026-04-06')//7 w from clean.orders) using(restaurant_id,w)"""))
#% Weekly changes around launch | Compare each week’s gap between the groups with the gap in week 7, May 18 to 24. Skip week 8 because some ads started early. Stop before the comparison cities receive Boost.
from itertools import combinations
from scipy.stats import ttest_ind
charts=root/'reports/charts'
charts.mkdir(parents=True,exist_ok=True)
def publish(fig,name):
    fig.tight_layout(pad=1.5)
    for ext in ['svg','png']:
        fig.savefig(charts/f'{name}.{ext}',dpi=260,bbox_inches='tight',facecolor='white')
    plt.close(fig)
    display(Image(filename=str(charts/f'{name}.png'),width=920))
assert roll.launch_date.nunique()==2 and roll.test_users.sum()>0
print(sql("""select city,min(date) first_seen,sum(clicks) filter(where not post_launch) early_clicks
from analysis.campaign_day group by city order by city"""))
reference=7
weeks=list(range(1,8))+list(range(9,16))
events=[]
checks=[]
for m in ['orders','gmv']:
    base=period(reference,reference)[m]
    for w in weeks:
        v=period(w,w)[m]
        events.append([m,w,w-9,v.loc[True].mean(),v.loc[False].mean(),*estimate(v-base)])
    for name,series in [('primary',diff[m]),('baseline slope',slopes[m]),
                        ('placebo W1–3 to W5–7',(period(5,7)-period(1,3))[m]),
                        ('placebo W1–2 to W3–4',(period(3,4)-period(1,2))[m]),
                        ('W4–7 to W9–12',(period(9,12)-period(4,7))[m]),
                        ('W1–7 to W13–15',(period(13,15)-pre)[m]),
                        ('extend baseline trend',diff[m]-8*slopes[m])]:
        p=ttest_ind(series.loc[True],series.loc[False],equal_var=False).pvalue
        checks.append([m,name,*estimate(series),p])
    for name in roll.city:
        checks.append([m,'omit '+name,*estimate(diff[m].drop(name,level='city')),np.nan])
    # All 126 assignments. Descriptive reference under exchangeable city labels.
    values=diff[m].to_numpy()
    null=[]
    for ids in combinations(range(len(values)),4):
        null.append(values[list(ids)].mean()-np.delete(values,ids).mean())
    p=np.mean(np.abs(null)>=abs(estimate(diff[m])[0])-1e-8)
    checks.append([m,'label permutation',estimate(diff[m])[0],np.nan,np.nan,p])
ev=pd.DataFrame(events,columns=['metric','study_week','relative_week','early','later','effect','low95','high95'])
save(ev,'event_study')
fig,axes=plt.subplots(2,2,figsize=(11,6.8),sharex=True)
for i,(m,label,scale) in enumerate([('gmv','GMV (thousand INR)',1000),('orders','Deliveries',1)]):
    z=ev[ev.metric==m]
    l,r=axes[i]
    for ax in (l,r):
        ax.axvspan(-.5,6.4,color=teal,alpha=.065)
        ax.axvline(-.5,color=teal,lw=1,ls='--')
        ax.grid(axis='y',alpha=.15)
        ax.set_xticks([-8,-6,-4,-2,0,2,4,6])
        ax.set_xlim(-8.5,6.4)
    for side,color in [('early',teal),('later',blue)]:
        for postflag,h in z.groupby(z.relative_week>=0):
            l.plot(h.relative_week,h[side]/scale,'o-',ms=4,color=color,label=side.title() if not postflag else None)
    r.axhline(0,color='#58647a',lw=1)
    r.errorbar(z.relative_week,z.effect/scale,yerr=(z.high95-z.effect)/scale,fmt='o',color=blue,capsize=3,ms=5)
    l.set_title(label+' per city')
    r.set_title('Gap change vs −2  ·  '+label)
    l.legend(frameon=False,ncol=2,fontsize=8,loc='upper left')
    if i:
        for ax in (l,r): ax.set_xlabel('Weeks from June 1 launch')
fig.suptitle('Boost rollout   /   Weekly means and pointwise 95% intervals',fontsize=15,weight='bold')
publish(fig,'event_study')
#% How much do the assumptions matter? | Account for differences between cities and changes common to each week. Check rainfall and festivals separately. Leave traffic out because Boost itself could change visits. A blank interval means no interval was calculated.
balanced=panel[panel.w.isin(weeks)].copy()
balanced['treat']=(balanced.early & (balanced.w>=9)).astype(float)
def within(col):
    return (balanced[col]-balanced.groupby('city')[col].transform('mean')
            -balanced.groupby('w')[col].transform('mean')+balanced[col].mean())
for m in ['orders','gmv']:
    for variables in [['treat'],['treat','rain','festivals']]:
        X=np.column_stack([within(v) for v in variables])
        coef=np.linalg.lstsq(X,within(m),rcond=None)[0][0]
        if len(variables)==1:
            assert np.isclose(coef,estimate(diff[m])[0])
        checks.append([m,'FE '+' + '.join(variables),coef,np.nan,np.nan,np.nan])
    prop=post.loc[True,m].mean()-pre.loc[True,m].mean()*post.loc[False,m].mean()/pre.loc[False,m].mean()
    checks.append([m,'proportional counterfactual',prop,np.nan,np.nan,np.nan])
    checks.append([m,'exclude festival week',*estimate(balanced[(balanced.w>=9)&(balanced.w!=12)].groupby(['early','city'])[m].mean()-pre[m]),np.nan])
rob=pd.DataFrame(checks,columns=['metric','specification','effect_per_city_week','low95','high95','p_two_sided'])
save(rob,'robustness_results')
display(rob.round(4))
print(rob[rob.metric=='gmv'].round(4).to_string(index=False))
#% Advertisers and other restaurants | Compare restaurant mix and prices before launch. Keep the same restaurants in each group across both periods. Since restaurants chose whether to buy ads, these changes alone cannot establish an effect.
mix=pd.crosstab(roster.cuisine,roster.launch_date,normalize='columns')*100
display(mix.round(2))
print('Largest cuisine gap in percentage points',mix.diff(axis=1).iloc[:,1].abs().max())
adoption=sql("""with buyers as (select distinct restaurant_id from analysis.campaign_day
 where date between '2026-06-01' and '2026-07-19' and (impressions>0 or clicks>0))
select b.restaurant_id is not null as buyer, o.date>='2026-06-01' as post_period,
count(distinct o.restaurant_id) as merchants,countif(status='delivered') deliveries,sum(gmv_inr) gmv
from mart.fct_order o join clean.cities using(city) left join buyers b using(restaurant_id)
where launch_date='2026-06-01' and (o.date<'2026-05-25' or o.date between '2026-06-01' and '2026-07-19')
group by all order by 1,2""")
print(adoption.to_string(index=False))
save(adoption,'advertiser_split')
save(mix.reset_index(),'baseline_cuisine')
cross=sql((root/'backend/impact.sql').read_text()).iloc[0]
assert np.allclose([cross.lift,cross.extra,cross.iroas],[est[k][0] for k in ['additional_orders','additional_gmv_inr','incremental_roas']])
fig,ax=plt.subplots(figsize=(8,3))
for i,(v,name,color) in enumerate([(est['incremental_roas'][0],'Incremental estimate',teal),(matched/spend,'Attributed proxy',blue)]):
    ax.barh(i,v,height=.38,color=color)
    ax.text(v+.05,i+.26,f'{v:.2f}×',color=color,weight='bold')
lo,hi=est['incremental_roas'][1:]
ax.plot([lo,hi],[0,0],color='#132636',marker='|',ms=12,lw=2)
ax.axvline(0,color='gray',lw=.8)
ax.set(yticks=[0,1],yticklabels=['Incremental estimate','Attributed proxy'],xlim=(-.5,3.5),ylim=(-.45,1.55),xlabel='Delivered item value per rupee spent')
ax.set_title('Early cities   /   June 1–July 19   •   whisker shows 95% interval')
publish(fig,'matched_returns')
db.close()
