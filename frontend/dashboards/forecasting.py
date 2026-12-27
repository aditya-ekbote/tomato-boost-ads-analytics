import plotly.graph_objects as go
import streamlit as st
from backend import forecasting as fc


@st.cache_data(max_entries=2,ttl=600,show_spinner="Loading daily history…")
def load(revision):
    return fc.panel()


def render(revision):
    st.title("Forecasting")
    st.caption("Historical simulation  /  Daily predictions after the last observed date")
    panel=load(revision)
    a,b,c,d=st.columns(4)
    key=a.selectbox("Metric",list(fc.METRICS),format_func=fc.METRICS.get)
    city=b.selectbox("City",["India",*sorted(panel.city.unique())])
    h=c.selectbox("Days ahead",fc.HORIZONS,index=1)
    model=d.selectbox("Model",["Auto",*fc.MODELS])
    try:
        t=fc.series(panel,city)
        r,summary=fc.forecast(t,key,h,model)
    except ValueError as exc:
        st.warning(str(exc))
        return
    row=summary[summary.selected].iloc[0]
    a,b,c=st.columns(3)
    rate=key in fc.RATES
    unit="₹" if key in ("gmv","spend") else ""
    a.metric("Mean daily rate" if rate else f"{h}-day forecast",f"{r.forecast.mean():.2f}%" if rate else f"{unit}{r.forecast.sum():,.0f}")
    b.metric("Rolling WAPE",f"{row.wape_pct:.1f}%")
    c.metric("95% band · observed coverage",f"{row.coverage95:.1f}%")
    fig=go.Figure()
    for q,alpha in [(95,.10),(80,.22)]:
        fig.add_scatter(x=r.date,y=r[f"high{q}"],line_width=0,showlegend=False,hoverinfo="skip")
        fig.add_scatter(x=r.date,y=r[f"low{q}"],line_width=0,fill="tonexty",fillcolor=f"rgba(218,50,75,{alpha})",name=f"{q}% interval",hoverinfo="skip")
    fig.add_scatter(x=t.index[-56:],y=t[key].tail(56),name="Observed",line_color="#52647f")
    fig.add_scatter(x=r.date,y=r.forecast,name="Forecast",line_color="#d62f47")
    fig.update_layout(title=f"{fc.METRICS[key]} · {city} · {row.model}",hovermode="x unified",legend_orientation="h")
    st.plotly_chart(fig,width="stretch")
    st.caption(f"Origin {t.index[-1]:%d %b %Y}. Bands show daily error ranges, not uncertainty in the total. An 80% band aims to contain 8 of 10 daily outcomes. Observed coverage was {row.coverage80:.1f}%.")
    if row.coverage95<90 or row.wape_pct>25:
        st.warning("Large errors or low coverage in replay. Treat this as an exploratory scenario.")
    st.subheader("Rolling validation")
    st.dataframe(summary.round(3),hide_index=True)
    st.caption("Auto minimises early rolling MAE. The final four origins are held out for checking. Rate errors use percentage points. Rollout shifts and payment outages may recur differently.")
    st.download_button("Download daily forecast",r.to_csv(index=False),"forecast.csv","text/csv",on_click="ignore")

