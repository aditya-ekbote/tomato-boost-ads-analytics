import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st
from backend.runtime import configure_dashboard

if st.runtime.exists():
    configure_dashboard()

from backend import dashboard as data, database

st.set_page_config(
    page_title="Tomato Boost · Analytics", page_icon="🍅", layout="wide", initial_sidebar_state="auto"
)
st.html("<style>" + Path(__file__).with_name("style.css").read_text() + "</style>")

PAGES = {
    "Overview": ("dashboard", "Executive overview"),
    "Advertising": ("ads_click", "Advertising performance"),
    "Cities & cuisines": ("map", "Cities & cuisines"),
    "Restaurants": ("storefront", "Restaurant performance"),
    "Campaigns": ("campaign", "Campaign performance"),
    "Incrementality": ("science", "Incrementality"),
    "Week 21": ("troubleshoot", "Week 21 investigation"),
    "AI analyst": ("auto_awesome", "AI analyst"),
    "Budget Optimiser": ("account_balance_wallet", "Budget Optimiser"),
    "Forecasting": ("show_chart", "Forecasting"),
    "Anomaly Monitor": ("monitor_heart", "Anomaly Monitor"),
    "Metric definitions": ("menu_book", "Metric definitions"),
}


@st.cache_data(ttl=600, max_entries=4, show_spinner="Preparing your performance report…")
def fetch(role, restaurant, revision):
    return data.load(role, restaurant)


@st.cache_data(ttl=600, max_entries=2, show_spinner=False)
def directory(revision):
    return data.demo_restaurants()


def restaurant_picker(revision):
    st.badge("Demo Mode", icon=":material/storefront:", color="red")
    st.caption("Explore simulated restaurant accounts. Search by name, city or ID.")
    restaurants = directory(revision).set_index("restaurant_id")
    default = data.identity()
    if default not in restaurants.index:
        raise PermissionError("Unknown default restaurant")
    city = st.selectbox("City", ["All cities", *sorted(restaurants.city.unique())],
                        key="filter_demo_city")
    if city != "All cities":
        restaurants = restaurants[restaurants.city == city]
    cuisines = ["All cuisines", *sorted(restaurants.cuisine.unique())]
    if st.session_state.get("filter_demo_cuisine") not in cuisines:
        st.session_state.pop("filter_demo_cuisine", None)
    cuisine = st.selectbox("Cuisine", cuisines, key="filter_demo_cuisine")
    if cuisine != "All cuisines":
        restaurants = restaurants[restaurants.cuisine == cuisine]
    labels = (restaurants.name + " · " + restaurants.city + " · " + restaurants.index).to_dict()
    # A filter change can remove the current account. Keep dates independent.
    key = "filter_demo_restaurant"
    if st.session_state.get(key) not in labels:
        st.session_state[key] = default if default in labels else next(iter(labels))
    return st.selectbox("Restaurant", list(labels), format_func=labels.get, key=key)


def reset():
    for key in list(st.session_state):
        if key.startswith("filter_"):
            del st.session_state[key]


def render():
    # The launcher chooses the account type. Browser settings cannot switch it.
    merchant = sys.argv[1:] == ["restaurant"]
    if sys.argv[1:] and not merchant:
        st.error("Unknown dashboard mode.")
        return
    revision = database.PATH.stat().st_mtime_ns
    role, rid = "internal", None
    with st.sidebar:
        st.html("""<div class="brand"><b>↗</b>tomato <span>Boost</span></div>""")
        if merchant:
            st.html('<div class="filters">RESTAURANT PORTAL</div>')
            if data.demo_enabled():
                role, rid = "demo", restaurant_picker(revision)
            else:
                role, rid = "restaurant", data.identity()
                st.caption("Fixed demo account · Only your restaurant is shown.")
            section = "Merchant"
        else:
            section = st.radio(
                "Navigate",
                list(PAGES),
                index=list(PAGES).index("AI analyst") if st.query_params.get("view") == "analyst" else 0,
                format_func=lambda k: f":material/{PAGES[k][0]}:  {k}",
                label_visibility="collapsed",
                key="navigation",
            )
        st.caption("India · INR · IST")
    if section in ("Budget Optimiser", "Forecasting", "Anomaly Monitor"):
        from frontend.dashboards import budget_optimizer, forecasting, anomaly_monitor

        {
            "Budget Optimiser": budget_optimizer,
            "Forecasting": forecasting,
            "Anomaly Monitor": anomaly_monitor,
        }[section].render(revision)
        return
    if section in ("Incrementality", "Metric definitions", "AI analyst"):
        st.title(PAGES[section][1])
        if section == "AI analyst":
            from frontend.components import analyst

            analyst.render()
        else:
            from frontend.dashboards import studies

            (studies.incrementality if section == "Incrementality" else studies.definitions)()
        return
    frame, bounds, traffic, study = fetch(role, rid, revision)
    st.title("Boost performance" if merchant else PAGES[section][1])
    choices = {}
    if merchant:
        date_col, reset_col = st.sidebar, st.sidebar
    else:
        if section == "Week 21":
            st.caption("Study weeks 20 and 21 · August 17–30, 2026")
        else:
            st.caption("Delivered sales and Boost activity  ·  Monday–Sunday weeks")
        date_col, city, cuisine, more, reset_col = st.columns(
            [2.1, 1.55, 1.55, 1.05, 0.85], vertical_alignment="bottom"
        )

        def choose(col, key):
            choices[key] = col.multiselect(
                key.title(),
                sorted(frame[key].dropna().unique()),
                placeholder="All "
                + dict(
                    city="cities", cuisine="cuisines", restaurant="restaurants", campaign="campaigns"
                )[key],
                key="filter_" + key,
            )

        choose(city, "city")
        choose(cuisine, "cuisine")
        with more.popover("More", icon=":material/tune:", width="stretch"):
            choose(st, "restaurant")
            choose(st, "campaign")
    dates = date_col.date_input(
        "Reporting period",
        bounds,
        min_value=bounds[0],
        max_value=bounds[1],
        format="DD/MM/YYYY",
        key="filter_dates",
        help="Inclusive dates in Indian Standard Time.",
    )
    reset_col.button("Reset", on_click=reset, width="stretch", icon=":material/restart_alt:")
    if len(dates) != 2:
        st.info("Select an end date to continue.")
        return
    if merchant:
        label = "Demo Mode · Simulated account" if role == "demo" else "Restaurant demo"
        st.caption(f"{label}  ·  {dates[0]:%d %b %Y} – {dates[1]:%d %b %Y}")
    else:
        hidden = choices["restaurant"] + choices["campaign"]
        if hidden:
            st.caption(
                "Additional filters · " + ", ".join(hidden[:4]) + (" …" if len(hidden) > 4 else "")
            )
    filtered = data.select(frame, *dates, choices)
    if filtered.empty:
        st.info("No records match these filters. Change your selection or reset filters.")
        return
    if merchant:
        from frontend.dashboards import restaurant_dashboard

        restaurant_dashboard.render(filtered, dates)
        return
    from frontend.dashboards import ads_dashboard

    prior = data.previous(frame, dates, choices, bounds)
    ads_dashboard.render(
        filtered,
        dates,
        choices,
        traffic,
        study,
        dates == bounds and not any(choices.values()),
        section,
        prior,
    )


try:
    render()
except (OSError, PermissionError):
    st.error(
        "Report unavailable. Check the local database, study files and configured restaurant account."
    )
