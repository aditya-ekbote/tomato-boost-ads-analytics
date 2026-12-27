import pandas as pd
import plotly.express as px
import streamlit as st
from backend.dashboard import aggregate, BASE

NAMES=dict(gmv='GMV',orders='Delivered orders',spend='Boost spend',impressions='Impressions',
           clicks='Clicks',ctr='CTR',conversion='Orders per click',credited='Attributed orders',
           roas='Attributed ROAS',advertisers='Active advertisers',cpa='Cost per attributed order',revenue='Attributed revenue',iroas='Incremental ROAS',
           aov='AOV',w20='Week 20',w21='Week 21',change='GMV change')
COLORS=['#087e77','#d04d41','#5269b0','#c28724','#894e90','#318ab0','#675d52','#a84268','#536d38']


def fmt(key,x):
    if pd.isna(x):
        return '—'
    if key in ['gmv','revenue','spend','cpa','aov','w20','w21','change']:
        return f'₹{x:,.2f}'
    if key in ['roas','iroas']:
        return f'{x:.3f}×'
    if key in ['ctr','conversion']:
        return f'{x:.2f}%'
    return f'{x:,.0f}'


ICONS=dict(orders='shopping_bag',advertisers='storefront',cpa='sell',aov='receipt_long',gmv='currency_rupee',spend='account_balance_wallet',revenue='payments',
           roas='trending_up',iroas='insights',clicks='ads_click',ctr='percent',
           conversion='conversion_path',impressions='visibility',credited='shopping_bag',
           w20='calendar_today',w21='calendar_today',change='swap_vert')
HELP=dict(gmv='Delivered item value before discounts, excluding fees.',
          orders='Completed deliveries. Failed payments and cancellations are excluded.',
          advertisers='Distinct restaurants recording served impressions or clicks.',
          spend='Recorded charges on Boost clicks, including over-budget activity.',
          revenue='Gross delivered item value credited to Boost clicks using the 24-hour rule.',
          cpa='Total click charges divided by attributed deliveries.',
          roas='Attributed delivered item value divided by click charges. Sales has not confirmed the exact attribution rule.',
          iroas='Estimated additional GMV per rupee spent in the early cities. The confidence interval includes zero.',
          ctr='Clicks divided by served impressions.',conversion='Attributed deliveries divided by all clicks. One click may receive multiple orders.',
          credited='Deliveries matched to the latest eligible click within 24 hours, grouped by click date.')


def cards(row,keys,n=3,prior=None):
    for start in range(0,len(keys),n):
        with st.container(key='kpis_'+str(start)):
            for col,key in zip(st.columns(n),keys[start:start+n]):
                delta=None
                if prior is not None and key!="iroas" and prior[key]>0 and pd.notna(row[key]):
                    delta=f"{(row[key]/prior[key]-1)*100:+.1f}%"
                col.metric(NAMES[key],fmt(key,row[key]),delta=delta,delta_color="off" if key=="spend" else "normal",
                           icon=f':material/{ICONS[key]}:',help=HELP.get(key))


def table(df,fields=None,key=None):
    if fields:
        df=df[fields]
    if df.empty:
        st.info('No activity in this selection.')
        return
    if len(df)>50:
        pages=(len(df)+49)//50
        page=st.selectbox(f"Page · {len(df):,} rows",range(1,pages+1),key=key or "pages_"+df.columns[0],
                          format_func=lambda v:f"{v} of {pages}",width=170)
        df=df.iloc[(page-1)*50:page*50]
    numeric={k:(lambda v,k=k:fmt(k,v)) for k in df if k in NAMES}
    if 'week' in df:
        numeric['week']=lambda x:x.strftime('%d %b %Y')
    labels={k:NAMES.get(k,k.title()) for k in df}
    styled=df.rename(columns=labels).style.format({labels[k]:v for k,v in numeric.items()},na_rep='—')
    st.dataframe(styled,hide_index=True,width='stretch',height=min(435,40+35*len(df)))


def chart(fig,title,unit='',height=335):
    fig.update_layout(title=dict(text=f'<b>{title}</b>',font_size=16,x=.045),height=height,
        colorway=COLORS,paper_bgcolor='white',plot_bgcolor='white',
        margin=dict(l=68,r=30,t=62,b=48),font_color='#35435a',bargap=.29,
        legend=dict(orientation='h',y=-.24,title_text=''),hovermode='closest')
    fig.update_xaxes(title=None,showgrid=False,automargin=True,tickfont_color='#637083')
    fig.update_yaxes(title=None,automargin=True,gridcolor='#e9edf3',tickfont_color='#637083',tickprefix='₹' if unit=='₹' else '',
                     ticksuffix=unit if unit!='₹' else '')
    if fig.data and fig.data[0].type=='scatter':
        fig.update_xaxes(tickformat='%d %b',nticks=5)
        fig.update_traces(line_width=2.5,marker_size=5,hovertemplate='%{x|%d %b} · '+('₹' if unit=='₹' else '')+'%{y:,.2f}'+('' if unit=='₹' else unit)+'<extra>%{fullData.name}</extra>')
        if len(fig.data)==1:
            fig.update_traces(line_color=COLORS[0])
            if len(fig.data[0].y)>1 and unit=='₹':
                fig.update_traces(fill='tozeroy',fillcolor='rgba(8,126,119,.08)')
    elif fig.data:
        fig.update_layout(barcornerradius=4)
    st.plotly_chart(fig,width='stretch',theme=None,config={'displaylogo':False,'displayModeBar':False})


def trends(d,dates,merchant=False):
    weekly=aggregate(d,'week')
    index=pd.date_range(pd.Timestamp(dates[0]).to_period('W').start_time,dates[1],freq='W-MON')
    weekly=weekly.set_index('week').reindex(index).rename_axis('week').reset_index()
    weekly[BASE]=weekly[BASE].fillna(0)
    if not merchant:
        compare=st.toggle('Compare cities',value=False,help='Split the weekly GMV trend by city.')
    left,right=st.columns(2)
    with left:
        if merchant:
            chart(px.line(weekly,x='week',y='revenue',markers=True),'Weekly attributed revenue','₹')
        else:
            if compare:
                x=d.assign(week=d.day_.dt.to_period('W').dt.start_time).groupby(['city','week']).gmv.sum().reset_index()
                fig=px.line(x,x='week',y='gmv',color='city',color_discrete_sequence=COLORS,markers=len(index)==1)
            else:
                fig=px.line(weekly,x='week',y='gmv',markers=True)
            chart(fig,'Weekly delivered GMV','₹')
    with right:
        fig=px.bar(weekly,x='week',y='spend',color_discrete_sequence=['#ec5149'])
        fig.update_xaxes(tickformat='%d %b',nticks=5)
        fig.update_traces(hovertemplate='%{x|%d %b} · ₹%{y:,.2f}<extra></extra>')
        chart(fig,'Weekly Boost spend','₹')
    st.subheader('Weekly performance')
    st.caption('Weeks begin on Monday. The first and last weeks include only selected dates.')
    table(weekly,['week']+([] if merchant else ['gmv'])+['spend','impressions','clicks','ctr','credited','conversion','revenue','roas'])

