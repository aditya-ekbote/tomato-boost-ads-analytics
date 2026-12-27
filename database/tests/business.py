"""Compare all result cells against equivalent calculations at different grains."""
from pathlib import Path
import math
import sys

ROOT=Path(__file__).resolve().parents[2]
if sys.prefix==sys.base_prefix:
    sys.path.insert(0,str(ROOT/'.deps'))
import duckdb

db=duckdb.connect(str(ROOT/'database/tomato.duckdb'),read_only=True)
db.execute("SET search_path='mart,clean,analysis'")
checked=set()


def rows(sql):
    return db.execute(sql).fetchall()


def verify(i,reference):
    file,=ROOT.glob(f'sql/questions/q{i:02}_*.sql')
    actual=rows(file.read_text(encoding='utf-8-sig'))
    expected=rows(reference) if isinstance(reference,str) else reference
    if not expected or len(actual)!=len(expected):
        raise AssertionError((i,len(actual),len(expected)))
    for left,right in zip(actual,expected):
        for x,y in zip(left,right,strict=True):
            if x!=y and not (isinstance(x,float) and math.isclose(x,y,rel_tol=1e-11,abs_tol=1e-9)):
                raise AssertionError((i,left,right))
    checked.add(i)
    print(file.stem,len(actual),'rows OK')


verify(1,"SELECT sum(delivered),sum(delivered_items_inr) FROM orders_city_day")
verify(2,"""SELECT count(*) FROM (SELECT restaurant_id FROM fct_impression WHERE impressions>0
            UNION SELECT restaurant_id FROM fct_click)""")
verify(3,"SELECT sum(clicks),sum(impressions),100*sum(clicks)/sum(impressions) FROM campaign_day")
verify(4,"""SELECT sum(converted_clicks),sum(attributed_orders),sum(clicks),
          100*sum(converted_clicks)/sum(clicks) FROM fct_campaign_day""")
verify(5,"SELECT sum(cost_inr::decimal(18,2)) FROM raw.ad_clicks")
verify(6,"""SELECT sum(attributed_inr),sum(spend_inr),sum(attributed_inr)/sum(spend_inr)
          FROM fct_campaign_day""")
verify(7,"""SELECT city,served,n,100*n/served FROM
 (SELECT city,sum(impressions) served FROM fct_impression GROUP BY city)
 JOIN (SELECT city,count(*) n FROM fct_click GROUP BY city) USING(city) ORDER BY 4 DESC,1""")
verify(8,"""SELECT cuisine,sum(clicks),sum(attributed_orders),100*sum(attributed_orders)/sum(clicks),
 count(distinct restaurant_id) FROM fct_campaign_day JOIN dim_restaurant USING(restaurant_id)
 WHERE clicks>0 GROUP BY cuisine ORDER BY 4 DESC,1""")
launch=[]
for basis,field in [('first_activity','first_day'),('scheduled','scheduled')]:
    n,d,a,b=rows(f"""WITH starts AS (
      SELECT restaurant_id,min(date) first_day,min(start_date) scheduled FROM fct_impression
      JOIN dim_campaign USING(campaign_id,restaurant_id) WHERE impressions>0 GROUP BY restaurant_id)
      SELECT count(distinct restaurant_id),count(distinct IF(first_day!=scheduled,restaurant_id,NULL)),
      sum(IF(date<{field},gmv_inr,0))/countif(date<{field}),
      sum(IF(date>={field},gmv_inr,0))/countif(date>={field})
      FROM fct_order JOIN starts USING(restaurant_id) WHERE status='delivered'""")[0]
    launch.append((basis,n,d,a,b,b-a,100*(b-a)/a))
verify(9,launch)
weekly=rows("""SELECT monday,sum(gmv_inr) FILTER(WHERE city='Kolkata'),sum(gmv_inr),count(distinct city)
 FROM fct_order JOIN dim_date USING(date) GROUP BY monday ORDER BY monday""")
if len(weekly)!=26 or any(r[3]!=9 for r in weekly):
    raise AssertionError('Incomplete weekly coverage')
from datetime import timedelta
kol=[]
for j,(day,value,_,_) in enumerate(weekly):
    old=weekly[j-1][1] if j else None
    kol.append((day,day-timedelta(days=7),old,value,value-old if j else None,
                100*(value-old)/old if j else None))
verify(10,sorted(kol,key=lambda x:(x[3],x[0])))
counts=rows("SELECT status,count(distinct order_id) FROM raw.orders GROUP BY status ORDER BY status")
verify(11,[(s,n,100*n/sum(r[1] for r in counts)) for s,n in counts])
ranking=rows("""SELECT restaurant_id,name,city,sum(spend_inr) paid
 FROM campaign_day JOIN dim_restaurant USING(restaurant_id,city)
 GROUP BY ALL HAVING sum(spend_inr)>0 ORDER BY paid DESC,restaurant_id""")
verify(12,[r for r in ranking if r[3]==ranking[0][3]])
k=math.ceil(len(ranking)/10)
top=sum(r[3] for r in ranking[:k])
total=sum(r[3] for r in ranking)
verify(13,[(k,len(ranking),top,total,100*top/total)])
india=[]
for basis,pair in [('study',weekly[19:21]),('ISO',[r for r in weekly if r[0].isocalendar().week in (20,21)])]:
    (a,_,v,_),(b,_,w,_)=pair
    india.append((basis,a,b,9,v,w,w-v,100*(w-v)/v))
verify(14,india)
verify(15,"SELECT count(distinct customer_id) FROM bridge_credit JOIN fct_order USING(order_id)")
print('Questions verified:',len(checked))
print('Attempt value, delivered net, delivered net plus fees:',rows("""
 SELECT sum(items_value_inr),sum(gmv_inr-discount_inr) FILTER(WHERE status='delivered'),
 sum(gmv_inr-discount_inr+delivery_fee_inr) FILTER(WHERE status='delivered') FROM fct_order"""))
print('Viewable denominator CTR:',rows("SELECT 100*sum(clicks)/sum(viewable_impressions) FROM campaign_day"))
db.close()
