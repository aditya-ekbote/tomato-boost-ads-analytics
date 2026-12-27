import streamlit as st
import plotly.express as px
from backend import budget_optimizer as opt


def reset():
    for k in list(st.session_state):
        if k.startswith("budget_"):
            del st.session_state[k]


def render(revision):
    st.title("Budget Optimiser")
    st.caption("Campaign simulator  /  Scheduled days only  /  Historical attribution, no causal guarantee")
    d=load(revision)
    start,end=d.day_.min().date(),(d.day_.max()-opt.pd.Timedelta(days=1)).date()
    a,b,c=st.columns(3)
    dates=a.date_input("Eligible dates",(start,end),min_value=start,max_value=end,key="budget_dates")
    cities=b.multiselect("Eligible cities",sorted(d.city.unique()),key="budget_cities")
    cuisines=c.multiselect("Eligible cuisines",sorted(d.cuisine.unique()),key="budget_cuisines")
    if len(dates)!=2:
        st.info("Choose the end of the simulation window.")
        return
    with st.expander("Allocation constraints"):
        x,y,z=st.columns(3)
        clicks=x.number_input("Minimum clicks",1,10000,100,key="budget_clicks")
        days=y.number_input("Minimum days",1,180,14,key="budget_days")
        change=z.slider("Maximum change (%)",0,50,35,key="budget_limit")
        floor=x.number_input("Minimum per campaign (₹)",0.,value=0.,key="budget_floor")
        cap=y.slider("Maximum budget share (%)",1,100,10,key="budget_cap")
        st.caption("Daily caps sum over observed days. Campaigns over their aggregate cap are excluded. At least two weeks with spend are required.")
    t,_=opt.prepare(d,*dates,cities,cuisines,clicks,days)
    if t.empty:
        st.warning("No campaigns qualify. Widen the window or relax the minimums.")
        st.button("Reset",on_click=reset)
        return
    a,b,c=st.columns(3)
    amount=a.number_input("Total budget (₹)",min_value=.01,value=round(t.spend.sum(),2),key=f"budget_total_{t.spend.sum():.2f}")
    objective=b.selectbox("Optimise for",opt.OBJECTIVES,key="budget_objective")
    risk=c.selectbox("Risk preference",list(opt.RISKS),index=1,key="budget_risk")
    st.caption(f"{len(t)} eligible campaigns · ₹{t.spend.sum():,.2f} historical spend · Conservative ±10%, balanced ±20%, aggressive ±35%, subject to tighter limits.")
    signature=(dates,cities,cuisines,clicks,days,change,floor,cap,amount,objective,risk)
    with st.container(horizontal=True):
        if st.button("Run optimisation",type="primary"):
            st.session_state.budget_run=signature
        st.button("Reset",on_click=reset)
    if st.session_state.get("budget_run")!=signature:
        st.info("Run the simulator to compare all three risk settings at this budget.")
        return
    summary,all_rows=opt.scenarios(t,budget=amount,objective=objective,max_change=change/100,minimum=floor,concentration=cap/100)
    row=summary[summary.scenario==risk].iloc[0]
    if row.status!="OK":
        st.warning(row.status)
        st.dataframe(summary,hide_index=True)
        return
    r=all_rows[all_rows.scenario==risk].copy()
    a,b,c,d=st.columns(4)
    a.metric("Spend transferred",f"₹{row.moved:,.0f}")
    b.metric("Modelled GMV change",f"₹{row.gmv_change:+,.0f}")
    c.metric("Credited order change",f"{row.orders_change:+,.1f}")
    d.metric("Attributed ROAS",f"{row.attributed_roas:.2f}×")
    st.caption("The simulation shrinks small samples toward the portfolio average and discounts marginal gains. Test shifts experimentally before committing funds.")
    x,y=st.columns(2)
    for column,label,subset in [(x,"Largest increases",r[r.change>0].nlargest(8,"change")),(y,"Largest reductions",r[r.change<0].nsmallest(8,"change"))]:
        if subset.empty:
            column.caption(label+" · none")
            continue
        column.plotly_chart(px.bar(subset.iloc[::-1],x=["spend","recommended"],y="campaign",orientation="h",barmode="group",
            title=label,labels={"value":"Spend (₹)","variable":"","campaign":""},color_discrete_sequence=["#94a3b8","#db3549"]),width="stretch")
    st.subheader("Scenario comparison")
    st.dataframe(summary.round(3),hide_index=True)
    st.caption("Weighted weekly ROAS standard deviation measures historical variability. It is not an interval for gains.")
    st.subheader("Campaign recommendations")
    st.dataframe(r.sort_values("change",ascending=False).round(3),hide_index=True)
    st.download_button("Download recommendations",r.to_csv(index=False),"recommendations.csv","text/csv",on_click="ignore")


@st.cache_data(max_entries=2)
def load(revision):
    return opt.history()

