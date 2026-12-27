from datetime import date

import pandas as pd
import plotly.express as px
import streamlit as st

from backend.dashboard import aggregate,bridge,changes
from frontend.components import analyst
from frontend.components.views import cards,chart,table,trends,NAMES,COLORS


def investigate(d,dates,choices,traffic):

    if dates[0]>date(2026,8,17) or dates[1]<date(2026,8,30):
        st.info('Include August 17–30, 2026 to compare both complete weeks.')
        return
    city=changes(d,'city')
    if city.empty:
        st.info('No data for either week.')
        return
    cards(city[['w20','w21','change']].sum(),['w20','w21','change'])
    st.caption('Week 20 · Aug 17–23   /   Week 21 · Aug 24–30. Tables start with the largest declines.')
    from frontend.dashboards.studies import incident
    if not any(choices.values()):
        incident()
    else:
        st.caption("Filtered results only. Reset filters for the national comparison and Kolkata checkout evidence.")
    with st.expander("City totals"):
        table(city)
    key=st.radio('Break down the change by',['cuisine','restaurant'],horizontal=True)
    with st.expander('Segment totals'):
        table(changes(d,key))
    if any(choices[k] for k in ['restaurant','campaign','cuisine']):
        st.info('Sessions are available only by city. Clear cuisine, restaurant and campaign filters to see the breakdown.')
        return
    target=st.selectbox('Explain the GMV change',list(city.city)+['All selected cities'],key='filter_target')
    sub=d if target=='All selected cities' else d[d.city==target]
    values=bridge(sub,traffic)
    if values is not None:
        fig=px.bar(x=['Traffic','Conversion','AOV'],y=values,color_discrete_sequence=[COLORS[1]])
        chart(fig,f'{target} · contribution to GMV change','₹')
        st.caption('Traffic is sessions. Conversion is deliveries per session. Contributions average all six calculation orders.')
        if target=='Kolkata':
            st.info('Day 3 found a spike in Android 7.4.0 UPI failures. Payment logs would be needed to confirm the cause.')


def render(d,dates,choices,traffic,study,full,section,prior):
    from backend.dashboard import snapshot
    if section=="Week 21":
        investigate(d,dates,choices,traffic)
        return
    row=snapshot(d)
    row["iroas"]=study.iroas if full else float("nan")
    if choices["campaign"]:
        st.caption("GMV covers all deliveries at campaign owners. Only attributed revenue is linked to ads.")
    if prior and section in ("Overview","Advertising"):
        st.caption(f"Relative changes vs {prior[0]:%d %b} – {prior[1]:%d %b %Y} · Deltas require a positive baseline.")
    if section=="Overview":
        cards(row,["gmv","orders","advertisers","iroas","roas","revenue","spend","ctr","conversion"],
              prior=prior[2] if prior else None)
        st.caption("Incremental ROAS · June 1–July 19 study only. The 95% interval includes zero. Attribution uses a provisional 24-hour window."
                   if full else "Incremental ROAS is unavailable for custom selections. Reset filters for the full rollout study.")
    elif section=="Advertising":
        cards(row,["spend","revenue","roas","impressions","clicks","ctr","credited","conversion","cpa"],
              prior=prior[2] if prior else None)
        if not row.impressions:
            st.info("No served impressions in this period. Undefined rates appear as a dash.")
            return
        st.caption("Spend is recorded click cost. The final day has incomplete attribution follow-up.")
        weekly=aggregate(d,"week")
        left,right=st.columns(2)
        with left:
            chart(px.line(weekly,x="week",y="ctr",markers=True),"Weekly CTR","%")
        with right:
            chart(px.line(weekly,x="week",y="conversion",markers=True),"Orders per click","%")
        table(weekly,["week","impressions","clicks","spend","credited","revenue","roas","cpa"])
        return
    if section=='Overview':
        trends(d,dates)
        if full:
            early=d[d.city.isin(['Bengaluru','Chennai','Pune','Hyderabad']) & d.day_.between('2026-06-01','2026-07-19')]
            matched=aggregate(early).iloc[0]
            chart(px.bar(x=['Sales proxy','Incremental estimate'],y=[matched.roas,study.iroas],
                         color=['Attributed','Incremental'],color_discrete_sequence=COLORS,
                         text=[f'{matched.roas:.2f}×',f'{study.iroas:.2f}×']).update_layout(showlegend=False),
                  'Same four early cities · June 1–July 19','×',270)
            st.caption('Sales reports 3×. Attribution can include organic orders. The rollout compares changes against later cities. Different pre-launch trends and an interval spanning zero limit causal conclusions.')
    elif section=='Cities & cuisines':
        st.subheader('City performance')
        cities=aggregate(d,'city').sort_values('gmv',ascending=False)
        chart(px.bar(cities,x='city',y='gmv',color_discrete_sequence=COLORS),'Delivered GMV by city','₹')
        table(cities)
        t=aggregate(d,'cuisine').sort_values('conversion',ascending=False)
        chart(px.bar(t,x='cuisine',y='conversion'),'Attributed orders per click by cuisine','%')
        table(t)
    elif section=='Campaigns':
        t=aggregate(d,['campaign','restaurant'])
        if t.empty:
            st.info('No campaign activity recorded for this period.')
            return
        leaders=t.nlargest(10,'spend').iloc[::-1]
        fig=px.bar(leaders,y='campaign',x='spend',orientation='h',color_discrete_sequence=COLORS)
        fig.update_xaxes(tickprefix='₹')
        chart(fig,'Top campaigns by spend',height=350)
        table(t.sort_values('spend',ascending=False),['campaign','restaurant','impressions','clicks','spend','credited','conversion','revenue','roas'])
    elif section=='Restaurants':
        key=st.selectbox('Rank restaurants by',['spend','gmv','clicks','conversion','roas'],format_func=NAMES.get)
        t=aggregate(d,['restaurant','city']).sort_values(key,ascending=False)
        fig=px.bar(t.head(8).iloc[::-1],x=key,y='restaurant',orientation='h')
        fig.update_xaxes(tickprefix='₹' if key in ['gmv','spend'] else '',ticksuffix={'conversion':'%','roas':'×'}.get(key,''))
        chart(fig,f'Top restaurants · {NAMES[key]}',height=370)
        table(t)



