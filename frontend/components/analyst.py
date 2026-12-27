import os
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import httpx
import streamlit as st


def ask(question):
    url=os.getenv('TOMATO_API_URL','http://127.0.0.1:8000/api/ask')
    with httpx.Client(timeout=110,trust_env=False) as client:
        response=client.post(url.removesuffix("/ask")+"/visualize",json={'question':question})
        response.raise_for_status()
        body=response.json()
    if not isinstance(body,dict) or not {'answer','value','sql'}<=body.keys():
        raise ValueError('Unexpected API response')
    return body


def render():
    st.caption('Ask a question about Boost performance. Each question starts a new analysis.')
    st.caption('Include dates or filters in your question. “This month” uses the last date available.')
    def suggest(text):
        st.session_state['question_input']=text

    with st.container(horizontal=True):
        for label,question in [('City CTR','Which city had the highest CTR?'),
                               ('Campaign leaders','Which campaign generated the most attributed orders?'),
                               ('Week 21','Why did GMV fall in week 21?'),
                               ('Compare ROAS','How does incremental ROAS compare with sales ROAS?')]:
            st.button(label,on_click=suggest,args=(question,))
    with st.form('analyst'):
        q=st.text_input('Your question',placeholder='Which campaign generated the most attributed orders?',max_chars=500,key='question_input')
        submit=st.form_submit_button('Ask analyst',type='primary',icon=':material/arrow_forward:')
    if submit:
        st.session_state.pop('last_answer',None)
        if not q.strip():
            st.warning('Enter a question.')
            return
        try:
            with st.spinner('Checking the data…'):
                result=ask(q.strip())
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == 429:
                st.warning("The analyst is busy. Wait a minute and try again.")
            else:
                st.error("The analyst service is unavailable. Please try again shortly.")
            return
        except (httpx.HTTPError,ValueError):
            st.error('No answer received. Check the analyst API connection and try again.')
            return
        st.session_state.last_answer=(q.strip(),result)
        history=st.session_state.setdefault("analyst_history",[])
        history.insert(0,(q.strip(),result))
        del history[15:]
        st.session_state["answer_sequence"]=st.session_state.get("answer_sequence",0)+1
    history=st.session_state.get("analyst_history",[])
    if history:
        idx=st.selectbox("Session history",range(len(history)),format_func=lambda i:f"{len(history)-i} · {history[i][0]}",key="history_"+str(st.session_state.get("answer_sequence",0)))
        question,result=history[idx]
        if not result["sql"]:
            st.info(result["answer"])
            return
        st.write(result["answer"])
        if result["value"] is not None and not any(c["kind"]=="kpi" for c in result.get("charts",[])):
            st.metric("Main result",result["value"])
        for chart in result.get("charts",[]):
            draw(chart, bool(result.get("trend")))
        if result.get("trend"):
            draw(result["trend"])
        for note in result.get("notes",[]):
            st.caption(note)
        for prefix in ("","supporting_"):
            if result.get(prefix+"sql"):
                frame=pd.DataFrame(result.get(prefix+"rows",[]))
                if not prefix:
                    plan=result.get("plan",{})
                    cols={f"dim{i}":group.replace("_"," ").title() for i,group in enumerate(plan.get("groups",[]))}
                    cols.update({f"amount{i}":item["title"] for i,item in enumerate(result.get("charts",[]))})
                    frame=frame.rename(columns=cols)
                if not frame.empty:
                    with st.expander("Supporting data" if prefix else "Query results"):
                        st.dataframe(frame,hide_index=True)
                        st.download_button("Download CSV",frame.to_csv(index=False),prefix+"answer.csv","text/csv",on_click="ignore",key="csv_"+prefix)
                with st.expander("Supporting SQL" if prefix else "Executed SQL"):
                    st.caption("Use the copy icon in the code block.")
                    st.code(result[prefix+"sql"],language="sql")


def draw(chart, has_trend=False):
    d=pd.DataFrame(chart["points"])
    kind,unit=chart["kind"],chart["unit"]
    if kind=="kpi":
        value=d.value.iloc[0]
        st.metric(chart["title"],("₹" if unit=="₹" else "")+f"{value:,.4f}".rstrip("0").rstrip(".")+("" if unit=="₹" else unit))
        if not has_trend:
            st.caption("One aggregate returned. Ask for a weekly breakdown to compare dates.")
        return
    color="series" if "series" in d and d.series.nunique()>1 else None
    if kind=="composition":
        fig=px.pie(d,names="label",values="value",hole=.62)
    elif kind=="line":
        fig=px.line(d,x="label",y="value",color=color,markers=True)
    elif kind=="ranking":
        fig=px.bar(d.iloc[::-1],x="value",y="label",orientation="h")
    elif kind=="interval" and "high" in d:
        fig=go.Figure(go.Bar(x=d.label,y=d.value,error_y=dict(type="data",symmetric=False,
            array=(d.high-d.value).fillna(0),arrayminus=(d.value-d.low).fillna(0))))
    else:
        fig=px.bar(d,x="label",y="value",color=color,barmode="group")
    fig.update_layout(title=chart["title"],xaxis_title=None,yaxis_title=None,legend_title=None,
                      height=max(340,32*len(d)) if kind=="ranking" else 340)
    axis=fig.update_xaxes if kind=="ranking" else fig.update_yaxes
    axis(tickprefix="₹" if unit=="₹" else "",ticksuffix="" if unit=="₹" else unit)
    if kind=="ranking":
        fig.update_traces(marker_color="#087e77",texttemplate="%{x:,.3f}"+unit if unit!="₹" else "₹%{x:,.2f}",textposition="auto")
    fig.update_layout(paper_bgcolor="white",plot_bgcolor="white",barcornerradius=5,
                      margin=dict(l=40,r=30,t=65,b=45),title_x=.04,font_color="#35435a")
    fig.update_xaxes(automargin=True,gridcolor="#e5ebf2")
    fig.update_yaxes(automargin=True,gridcolor="#e5ebf2")
    st.plotly_chart(fig,width="stretch",theme=None,config={"displaylogo":False})
