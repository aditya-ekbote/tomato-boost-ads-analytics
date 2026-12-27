import plotly.express as px
import streamlit as st
from backend import anomaly_detection as monitor


@st.cache_data(max_entries=2)
def load(revision):
    return monitor.candidates()


def render(revision):
    st.title("Anomaly Monitor")
    st.caption("Historical replay  /  End-of-day observations  /  No external notifications")
    x,p=load(revision)
    with st.expander("Sensitivity"):
        warning=st.slider("Warning score",2.,4.,3.,.25)
        critical=st.slider("Critical score",4.25,8.,5.,.25)
        st.caption("Budget overrun score starts at 3 and rises by 1 per 10% over cap. Other alerts use standardised deviations.")
    alerts=monitor.detect(x,warning,critical)
    a,b,c,d=st.columns(4)
    dates=a.date_input("Detection dates",(p.date.min().date(),p.date.max().date()),min_value=p.date.min().date(),max_value=p.date.max().date())
    if len(dates)!=2:
        return
    keep=alerts.date.dt.date.between(*dates)
    for col,key in [(b,"severity"),(c,"city"),(d,"metric")]:
        selected=col.multiselect(key.title(),sorted(alerts[key].unique()),placeholder="All")
        if selected:
            keep &= alerts[key].isin(selected)
    alerts=alerts[keep].sort_values("score",ascending=False)
    a,b,c=st.columns(3)
    a.metric("Critical",sum(alerts.severity=="Critical"))
    b.metric("Warning",sum(alerts.severity=="Warning"))
    c.metric("Consecutive repeats",alerts["repeat"].sum())
    if alerts.empty:
        st.info("No alerts match this selection.")
        return
    st.plotly_chart(px.bar(alerts.groupby(["date","severity"]).size().reset_index(name="alerts"),x="date",y="alerts",color="severity",
        color_discrete_map=dict(Critical="#dd354a",Warning="#eca84d"),title="Daily alert volume"),width="stretch")
    choice=st.selectbox("Investigate an alert · highest score first",alerts.id.tolist())
    row=alerts[alerts.id==choice].iloc[0]
    st.info(row.investigate)
    city,cells=monitor.investigate(x,p)
    view=x[(x.city==row.city)&(x.segment==row.segment)&(x.metric==row.metric)].sort_values("date")
    view=view[view.date.dt.date.between(*dates)]
    fig=px.line(view,x="date",y=["observed","expected"],markers=True,title=f"{row.city} · {row.segment} · {row.metric}",labels={"value":row.metric,"variable":""})
    fig.add_vline(x=row.date.timestamp()*1000,line_dash="dot")
    st.plotly_chart(fig,width="stretch")
    st.caption("Only qualifying observations appear. Peer and budget series show screened days. Click attribution is reported one day later.")
    if row.metric in ("failure","gmv","orders","conversion"):
        st.subheader("City diagnostics")
        st.dataframe(city[(city.city==row.city)&(city.date==row.date)][["metric","observed","expected","deviation","sample"]].round(2),hide_index=True)
        st.subheader("Checkout segments · excess failures")
        st.caption("Each row is a distinct payment segment relative to the city's historical rate. Affected restaurant counts can overlap. Associations do not establish cause.")
        st.dataframe(cells[(cells.city==row.city)&(cells.date==row.date)].head(12).round(2),hide_index=True)
    st.subheader("Alert log")
    st.caption("Change is percentage points for rates and relative percent otherwise. Impact is deviation from baseline. Never sum overlapping alerts.")
    st.dataframe(alerts.round(3),hide_index=True)
    st.download_button("Download alerts",alerts.to_csv(index=False),"alerts.csv","text/csv",on_click="ignore")

