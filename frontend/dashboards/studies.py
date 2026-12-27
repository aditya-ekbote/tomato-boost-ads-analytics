"""Internal reports backed by the validated rollout and incident exports."""
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from backend.database import ROOT
from frontend.components.views import COLORS,chart,table


@st.cache_data(max_entries=20,show_spinner=False)
def read(path,revision):
    return pd.read_csv(path)


def report(name):
    path=ROOT/"analysis"/"results"/(name+".csv")
    return read(path,path.stat().st_mtime_ns)


def incrementality():
    st.caption("Fixed study · Four early cities versus five later cities · April 6 – July 19, 2026")
    data=report("incrementality_results").set_index("measure")
    for col,key,label,prefix,suffix,n in zip(st.columns(3),
            ["additional_orders","additional_gmv_inr","incremental_roas"],
            ["Additional orders","Additional GMV","Incremental ROAS"],["","₹",""],["","","×"],[0,0,3]):
        r=data.loc[key]
        col.metric(label,f"{prefix}{r.estimate:,.{n}f}{suffix}")
        col.caption(f"95% interval · {prefix}{r.low95:,.{n}f}{suffix} to {prefix}{r.high95:,.{n}f}{suffix}")
    st.info("The estimates include zero within their uncertainty ranges. The rollout alone cannot establish whether Boost created additional demand.")
    early=report("rollout")
    one,two=st.columns(2)
    with one:
        vals=data.loc[["matched_attributed_roas","incremental_roas"],"estimate"]
        fig=go.Figure(go.Bar(x=["Attributed","Incremental"],y=vals,marker_color=COLORS[:2],
                            text=[f"{v:.3f}×" for v in vals],textposition="outside"))
        fig.update_yaxes(range=[0,vals.max()*1.24])
        chart(fig,"Matched returns","×",275)
    with two:
        st.subheader("Rollout timeline")
        for date,frame in early.groupby("launch_date"):
            label="Early access" if date==early.launch_date.min() else "Comparison group"
            st.markdown(f"**{pd.Timestamp(date):%d %B} · {label}**")
            st.write(", ".join(frame.city))
            st.caption(f"{frame.eligible.sum():,} restaurants  ·  {frame.test_users.sum():,} advertised in the study window")
    st.caption("Both returns use the early cities and the same ad spend. Attribution credits the latest qualifying click within 24 hours.")
    st.subheader("Before and after launch")
    metric=st.radio("Outcome",["orders","gmv"],horizontal=True,format_func=lambda x:{"orders":"Orders","gmv":"GMV"}[x])
    e=report("event_study")
    e=e[e.metric==metric]
    fig=px.line(e,x="relative_week",y=["early","later"],markers=True,color_discrete_sequence=COLORS)
    fig.add_vline(x=0,line_dash="dot")
    fig.update_layout(xaxis_title="Weeks from early launch",yaxis_title="Mean per city",legend_title=None,height=310)
    st.plotly_chart(fig,width="stretch")
    st.caption("April 6–May 24 vs June 1–July 19. Week −1 is excluded because some campaigns started early. Later cities had no ads in the test window.")
    fig=go.Figure(go.Scatter(x=e.relative_week,y=e.effect,mode="markers",marker_color=COLORS[0],
        error_y=dict(type="data",symmetric=False,array=e.high95-e.effect,arrayminus=e.effect-e.low95)))
    fig.add_hline(y=0,line_dash="dot")
    fig.update_layout(title="Event study · difference relative to week −2",height=325,
                      xaxis_title="Weeks from launch",yaxis_title="GMV per city (₹)" if metric=="gmv" else "Orders per city")
    st.plotly_chart(fig,width="stretch")
    st.caption("Vertical bars show 95% intervals. Differences before launch weaken the assumption that both groups would otherwise have followed parallel trends.")
    st.subheader("Sensitivity to study choices")
    robust=report("robustness_results")
    st.dataframe(robust[robust.metric==metric].drop(columns="metric").round(3),hide_index=True)
    st.caption("Results are per city-week. Window shifts, placebo dates, pre-trend adjustment and leaving cities out test how stable the result is. With only nine cities, use a randomized pilot before promising returns.")


def incident():
    weekly=report("weekly_performance")
    k=weekly[weekly.city=="Kolkata"].set_index("w")
    change=k.loc[21,"gmv"]-k.loc[20,"gmv"]
    st.caption("All nine cities combined · The national total rose even as Kolkata declined.")
    st.subheader("Kolkata checkout investigation")
    cards=st.columns(3)
    cards[0].metric("Kolkata GMV change",f"−₹{abs(change):,.2f}" if change<0 else f"₹{change:,.2f}",f"{100*change/k.loc[20,'gmv']:+.1f}%",delta_color="off")
    cards[1].metric("Payment failures",f"{k.loc[21,'payment_failed']:,.0f}",help=f"Week 20 recorded {k.loc[20,'payment_failed']:.0f} failures.")
    diag=report("payment_diagnostics")
    cells=diag[diag.w==21].sort_values("failed",ascending=False)
    top=cells.iloc[0]
    cards[2].metric("Highest failure count",f"{top.failed:,.0f} of {top.attempts:,.0f}",help=f"{top.platform} {top.app_version} · {top.payment_method}")
    a,b=st.columns(2)
    with a:
        weeks=k.loc[18:24].reset_index()
        fig=px.bar(weeks,x="w",y="gmv")
        fig.update_traces(marker_color=[COLORS[1] if w==21 else COLORS[0] for w in weeks.w])
        chart(fig,"Kolkata GMV · study weeks","₹",295)
    with b:
        days=report("incident_timeline")
        daily=days.groupby("day_")[["failed","attempts"]].sum().reset_index()
        daily["day_"]=pd.to_datetime(daily.day_)
        daily["rate"]=100*daily.failed/daily.attempts
        chart(px.line(daily,x="day_",y="rate",markers=True),"Android UPI failures","%",295)
    st.info(f"{top.platform.title()} {top.app_version} with {top.payment_method} accounted for {top.failed:.0f} failed attempts. The subsequent recovery points to a checkout incident. Payment logs would be needed to confirm the technical cause.")
    with st.expander("Platform, app version and payment method"):
        st.dataframe(cells.round(2),hide_index=True)
        st.dataframe(report("payment_changes"),hide_index=True)
    with st.expander("Affected restaurants"):
        r=report("restaurant_changes")
        st.caption(f"{(r.delta<0).sum()} of {len(r)} restaurants recorded lower GMV. Segment changes overlap and cannot be added together.")
        table(r.rename(columns={"gmv_20":"w20","gmv_21":"w21","delta":"change"}),key="incident_owners")


def definitions():
    from backend.query_planner import METRICS
    st.caption("Definitions used by the analyst and dashboards · INR · India Standard Time")
    st.info("An attributed order follows a click. An incremental order is one that would otherwise not have happened. Only a controlled comparison can estimate that difference.")
    st.markdown("**Attribution window** · Match the same customer and restaurant to the latest strictly earlier Boost click within 24 hours. Skip tied latest clicks. The last day has incomplete follow-up.")
    term=st.text_input("Find a metric",placeholder="Search GMV, CTR, conversion or ROAS")
    entries=[(v["name"],v["explanation"],v["limitations"]) for v in METRICS.values()]
    entries.extend([("Cost per attributed order","Click charges divided by attributed deliveries.","Undefined without attributed orders."),
        ("Session conversion","Delivered orders divided by sessions.","Used in the forecast and the incident analysis. This differs from ad conversion.")])
    matches=[v for v in entries if term.lower() in " ".join(v).lower()]
    if not matches:
        st.info("No definitions match. Try a shorter search.")
    for title,meaning,note in matches:
        with st.container(border=True):
            st.markdown(f"**{title}** · {meaning}")
            st.caption(note)

