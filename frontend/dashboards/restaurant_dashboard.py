import streamlit as st
from frontend.components.views import cards,trends,aggregate


def render(d,dates):
    r=d.iloc[0]
    st.subheader(r.restaurant)
    st.caption(f'{r.city}   ·   {r.cuisine}   ·   Demo account')
    row=aggregate(d).iloc[0]
    cards(row,['spend','revenue','roas','impressions','clicks','ctr','credited','conversion','cpa'])
    if not row.impressions:
        st.info('No Boost activity recorded in this period. A dash means a rate is unavailable.')
    st.caption('Attributed revenue can include orders customers would have placed anyway.')
    with st.expander('How to read these numbers'):
        st.markdown("""
**Impressions** count times Boost served your ad. **Clicks** count recorded taps, including repeats.
**CTR** is clicks divided by served impressions.

**Attributed orders** are deliveries credited to the same customer’s latest earlier click at your restaurant within 24 hours.
Ties are skipped. We group them by click date. The final day has incomplete follow-up.
**Orders per click** divides these deliveries by all clicks. A click can receive several orders.

**Cost per attributed order** divides spend by credited deliveries. A dash means no valid denominator.

**Attributed ROAS** estimates attributed item value per rupee charged for clicks.
Sales has not confirmed its exact policy. Measuring additional revenue requires a comparison group.
**GMV** includes all delivered items before discounts, excluding delivery fees.
""")
    trends(d,dates,True)
    st.metric('All delivered GMV',f'₹{row.gmv:,.2f}',help='Includes deliveries without an ad click.')


