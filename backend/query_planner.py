"""Plan only known catalog values and explicit calendar periods."""

import calendar
import re
from datetime import date, timedelta
from functools import lru_cache
from dataclasses import dataclass

import yaml
from .database import ROOT, connect
from .llm_provider import Clarify


def config(name):
    return yaml.safe_load((ROOT / "semantic_layer" / f"{name}.yml").read_text(encoding="utf8"))


MODEL = config("metrics")
METRICS = MODEL["metrics"]
DIMS = config("dimensions")
ALLOWED = config("relationships")
SYN = config("synonyms")


@dataclass
class Plan:
    metrics: list[str]
    groups: list[str]
    filters: dict
    periods: list
    direction: str
    limit: int
    ranked: bool


@lru_cache(maxsize=1)
def values():
    with connect() as db:
        items = db.execute("select restaurant_id,name,city,cuisine from clean.restaurants").fetchall()
        campaigns = db.execute("select campaign_id from clean.campaigns").fetchall()
        segments = db.execute(
            "select distinct platform,app_version,payment_method,status from clean.orders"
        ).fetchall()
    lookup = {
        k: {}
        for k in [
            "restaurant_id",
            "city",
            "cuisine",
            "campaign",
            "platform",
            "version",
            "payment",
            "status",
        ]
    }
    for rid, name, city, cuisine in items:
        lookup["restaurant_id"].update({rid.lower(): rid, name.lower(): rid})
        lookup["city"][city.lower()] = city
        lookup["cuisine"][cuisine.lower()] = cuisine
    lookup["campaign"] = {x.lower(): x for (x,) in campaigns}
    for row in segments:
        for k, x in zip(["platform", "version", "payment", "status"], row):
            if k == "version" and x == "web":
                continue
            lookup[k][x.lower()] = x
    return lookup


# Ask about unknown filters instead of silently returning a broader total.
VOCAB = set(
    """
a an and are as at be been both by can could did do does during each for from give had has have how i in is it
its me of on or our over per please report show tell that the their then these this those to us was we were what
when where which who why with would you your all across india indian national overall nationwide together combined
between through since complete last previous current prior study six day days daily month months monthly week weeks
weekly period date range first second half calendar full entire available dataset during compared compare comparison
vs versus change changed growth increase increased decrease decreased fall fell drop dropped difference absolute
percentage percent relative points up down plus rank ranked ranking top bottom highest lowest most best worst fewest
least once any breakdown split group grouped list total sum average count number many much calculate find get give
see show value values gross merchandise gmv aov revenue delivered deliveries completed orders order attempts attempt
cancelled cancellation failed payment failure failures rate rates method methods status app version versions platform
platforms city cities cuisine cuisines restaurant restaurants campaign campaigns id ids advertisers advertiser users
customer customers distinct unique ad ads advertising boost ran run used running advertised active spend spent spending
expense cost costs sales way measures return roas reported ctr click clicks clicked click-through through impressions
served attributed attribution led lead resulted result converted converting converts convert conversion share fraction
generated generate ordered same subsequently placed after before launch additional actual actually incremental impact
estimate estimated estimates comes come contributed contribution charged charges taps sponsored listings pay paid merchants times cost costs ratio highest lowest decline declined dip causal naive proxy price ranking based on sorted sort among within broken down data point results metrics metric trends trend breakdown grouped campaign restaurant restaurantwise citywise raw supplied launched ran launch caused cause explain happened change explain performance performing perform performed different doing matched
""".split()
) | {x.lower() for x in (*calendar.month_name, *calendar.month_abbr)}


def entities(q, strict=False):
    found = {}
    rest = q
    for k, options in values().items():
        if k == "status" and re.search("rate|share|percent|failure|cancellation", q):
            continue
        for name in sorted(options, key=len, reverse=True):
            if name not in rest:
                continue
            pat = r"(?<!\w)" + re.escape(name) + r"(?!\w)"
            if re.search(pat, rest):
                found.setdefault(k, set()).add(options[name])
                rest = re.sub(pat, " matched ", rest)
    if re.search(r"\b(r[a-z]{3}\d+|cmp\d+|\d+\.\d+\.\d+)\b", rest):
        raise Clarify("Restaurant ID, campaign or version unavailable. Check the identifier.")
    if re.search(
        r"\b(?:at|near|within|on|using|via|only|with|among|during|across|restaurant|campaign|platform|version|cuisine|method|city|status)\s+(?!(?:matched|least|payment|the|all|boost|ad|ads|advertising|week|last|this|each|that|sponsored|sales|orders?|attempts?|cities|restaurants?|campaigns?|customers?|id|by|in|for|spent|generated|has|had|is|was|ran|performed|converts|clicked|clicks?|gmv|aov|ctr|roas|spend|and|or|vs|versus|highest|lowest|top|bottom|best|most|"
        + "|".join(x.lower() for x in calendar.month_name if x)
        + r")\b)[a-z]{3,}\b",
        rest,
    ):
        raise Clarify("That filter is unavailable. Please check the requested scope.")
    if re.search(r"\b(except|excluding|exclude|without|other than|not in)\b", q):
        raise Clarify("Exclusion filters are unavailable. Please name the values to include.")
    if re.search(
        r"\b(?:in|from|for)\s+(?!(?:matched|gmv|ctr|aov|roas|spend|clicks|orders|impressions|the|all|boost|india|last|this|previous|week|that|restaurant|sponsored|ad|ads|advertising|campaign|app|version|city|cuisine|each|payment|"
        + "|".join(x.lower() for x in calendar.month_name if x)
        + r")\b)[a-z]{3,}\b",
        rest,
    ):
        raise Clarify("Please specify an available city, restaurant ID or date range.")
    if re.search(
        r"\bmatched\s*(?:,|(?:and|vs|versus|or)\b)\s*(?!and by\b|by how\b|matched\b|week\b|gmv\b|aov\b|ctr\b|spend\b)[a-z]{3,}\b",
        rest,
    ):
        raise Clarify("Please check each filter or specify available cities and periods.")
    if strict and set(re.findall(r"[a-z]+", rest)) - VOCAB:
        raise Clarify(
            "I could not verify every term. Please specify the metric and supported filters explicitly."
        )
    return {k: sorted(v) for k, v in found.items()}


def ranges(q, first, last):
    if any(int(y) != last.year for y in re.findall(r"\b(?:19|20)\d\d\b", q)):
        raise Clarify(f"Available dates are {first} through {last}.")
    iso = [date.fromisoformat(x) for x in re.findall(r"\b\d{4}-\d{2}-\d{2}\b", q)]
    months = []
    for word in re.findall(r"[a-z]+", q):
        for m in range(1, 13):
            if word in (calendar.month_name[m].lower(), calendar.month_abbr[m].lower()):
                months.append(m)
    weeks = re.findall(r"\bweek\s*[- ]?(\d+)", q)
    relative = re.findall(r"\b(last|this|previous) (week|month)\b", q)
    spans = []
    if sum(map(bool, [iso, months, weeks, relative])) > 1 or "iso week" in q:
        raise Clarify("Specify the periods using YYYY-MM-DD dates.")
    if re.search(r"\b(before|after|until|prior to|earlier than|later than)\b", q):
        raise Clarify("Please give an inclusive range with both endpoints in YYYY-MM-DD format.")
    if iso:
        if len(iso) == 4:
            spans = [tuple(iso[:2]), tuple(iso[2:])]
        elif len(iso) == 2 and re.search(r"\b(vs|versus|compare)\b", q):
            spans = [(v, v) for v in iso]
        elif len(iso) <= 2:
            spans = [(iso[0], last if "since" in q else iso[-1])]
    elif months:
        if re.search(r"\b\d{1,2}(st|th|nd|rd)?\b", re.sub(r"(top|bottom) \d+|\d+\.\d+\.\d+", "", q)):
            raise Clarify("Use YYYY-MM-DD for individual dates.")
        for m in months:
            spans.append(
                (
                    max(first, date(last.year, m, 1)),
                    min(last, date(last.year, m, calendar.monthrange(last.year, m)[1])),
                )
            )
    elif weeks:
        if re.search(r"\bweek\s*\d+\s*(?:to|and|vs|-)\s*\d+", q):
            raise Clarify("Please write both week numbers explicitly, e.g. week 20 vs week 21.")
        for w in weeks:
            start = first + timedelta(weeks=int(w) - 1)
            spans.append((start, start + timedelta(days=6)))
    elif relative:
        for which, unit in relative:
            start = last.replace(day=1) if unit == "month" else last - timedelta(days=last.weekday())
            if which == "this":
                spans.append((start, last))
            else:
                end = start - timedelta(days=1)
                spans.append((end.replace(day=1) if unit == "month" else end - timedelta(days=6), end))
    elif re.search(
        r"\b(today|yesterday|tomorrow|recent|quarter|year|last|previous|weeks|days|since|before|after|between)\b",
        q,
    ):
        raise Clarify(f"Which dates from {first} through {last}?")
    else:
        spans = [(first, last)]
    if not 1 <= len(spans) <= 2 or not all(first <= a <= b <= last for a, b in spans):
        raise Clarify(f"Available dates are {first} through {last}. Please specify one or two periods.")
    if len(spans) == 2:
        spans.sort()
        if re.search(r"\b(through|between|from|to)\b", q) and not re.search(
            "compare|versus|vs|change", q
        ):
            spans = [(spans[0][0], spans[1][1])]
        elif spans[0][1] >= spans[1][0]:
            raise Clarify("Please choose two distinct non-overlapping periods.")
    return spans


def make_plan(q, first, last, rules, model):
    if re.search(
        r"\b(?:week|month|day) over (?:week|month|day)\b|\b(?:mom|wow|yoy|trend(?!s? by))\b", q
    ) and not re.search("weekly|monthly|daily|by week|by month|by day", q):
        raise Clarify("Please name two periods for a change, or request weekly or monthly totals.")
    if re.search(
        r"\b(female|male|teenagers?|subscribers?|premium|new users|new customers|returning|loyal|discounted|weekends?|weekdays?|holiday|festival|cash|vegetarian|desktop|mobile|safari|lunch|dinner|breakfast|organic|non-boost|nonboost|active only|greater than|less than|above|below)\b|[<>]|\d+/\d+",
        q,
    ):
        raise Clarify("That restriction is unavailable. Please use catalog filters and ISO dates.")
    if re.search(
        r"\b(profit|margin|salary|refunds?|retention|competitor|weather|rainfall|forecast|predict|phone|emails?|addresses|budgets?|tax|net revenue|viewable|median|lifetime|churn|hour|hours)\b",
        q,
    ):
        raise Clarify("That measure or filter is unavailable.")
    if re.search(
        r"\b(?:by|per|each)\s+(?!(?:city|cities|cuisine|restaurant|campaign|platform|app version|version|payment method|status|order status|week|day|month|click|gmv|ctr|spend|ad spend|aov|roas|clicks|impressions|delivered orders|attributed revenue)s?\b)[a-z]+",
        q,
    ):
        raise Clarify(
            "That breakdown is unavailable. Please specify an approved dimension or ranking metric."
        )
    original = q
    filters = entities(q)
    periods = ranges(q, first, last)
    if re.search(r"\b(?:order conversion|conversion)\b", q) and not re.search("click|boost|ad ", q):
        raise Clarify("Do you mean attributed orders per Boost click or deliveries per session?")
    if re.fullmatch(r"(show( me)? )?(last month|week ?\d+|what happened last week)\??", q):
        raise Clarify(f"Which metric would you like for {periods[0][0]} to {periods[0][1]}?")
    if re.search(
        r"\b(by|per|each)\s+(customer|neighbou?rhood|user|region|state|country|zone|device|hour|gender|age)\b",
        q,
    ):
        raise Clarify("That filter or breakdown is unavailable.")
    for key, terms in SYN.items():
        if key in METRICS:
            for term in terms:
                q = q.replace(
                    term,
                    {"conversion": "click-to-order", "attributed_revenue": "attributed revenue"}.get(
                        key, key
                    ),
                )
    if re.search(r"\b(?:click conversion|order conversion)\b", q):
        q = q.replace("click conversion", "click-to-order").replace("order conversion", "click-to-order")
    metrics = []
    for piece in re.split(r"\s+(?:and|plus|vs|versus)\s+(?!then\b)|,", q):
        m = next((key for key, pattern in rules if re.search(pattern, piece)), None)
        if m and m not in metrics:
            metrics.append(m)
    if metrics:
        entities(original, strict=True)
    if metrics == ["orders"] and filters.get("status") in (["cancelled"], ["payment_failed"]):
        metrics = ["attempts"]
    if (
        filters.get("status") == ["delivered"]
        and metrics
        and all(METRICS[m]["filters"] == "delivered" for m in metrics)
    ):
        del filters["status"]
    if not metrics and re.search(r"\b(sales|revenue|best|performed|performing|performance)\b", q):
        raise Clarify("Which measure do you mean — delivered GMV, attributed revenue, CTR or spend?")
    groups = []
    rank = bool(
        re.search(r"\b(top|bottom|rank|highest|lowest|most|best|worst|fewest|(?<!at )least)\b", q)
    )
    for key, pat in [
        ("week", "weekly|by week|per week"),
        ("month", "monthly|by month|per month"),
        ("day", "daily|by day|per day"),
        ("city", r"cit(?:y|ies)"),
        ("cuisine", "cuisines?"),
        ("campaign", "campaigns?"),
        ("restaurant", "restaurants?"),
        ("platform", "platforms?"),
        ("version", "(?:app )?versions?"),
        ("payment", "payment methods?"),
        ("status", "(?:order )?status"),
    ]:
        if re.search(r"\b(?:" + pat + r")\b", q) and (
            key in ("week", "month", "day")
            or re.search(r"\b(by|per|each|which|across|breakdown)\b", q)
            or rank
        ):
            if key == "restaurant" and ("restaurant_id" in filters or metrics == ["advertisers"]):
                continue
            if key not in filters:
                groups.append(key)
    for k, v in filters.items():
        if len(v) > 1 and not re.search(r"combined|together", q):
            groups.append("restaurant" if k == "restaurant_id" else k)
    top = re.search(r"\b(?:top|bottom)\s+(\d+)", q)
    limit = (
        int(top[1])
        if top
        else (1 if re.search(r"which (city|cuisine|restaurant|campaign|platform)\b", q) else 20)
    )
    direction = "asc" if re.search(r"lowest|least|worst|bottom|fewest", q) else "desc"
    if len(groups) != len(set(groups)):
        groups = list(dict.fromkeys(groups))
    if not metrics:
        labels = [k + "=" + str(i) for k, v in filters.items() for i in range(len(v))]
        spans = [f"{a}/{b}" for a, b in periods]
        safe = q
        for name, rid in values()["restaurant_id"].items():
            if rid in filters.get("restaurant_id", []):
                safe = safe.replace(name, "[restaurant]")
        for cid in filters.get("campaign", []):
            safe = safe.replace(cid.lower(), "[campaign]")
        intent = model(
            safe,
            {k: v["explanation"] for k, v in METRICS.items() if k != "incremental"},
            DIMS,
            labels,
            spans,
        )
        metrics = intent.metrics
        if (groups and not set(groups) <= set(intent.groups)) or (rank and intent.aggregation != "rank"):
            raise Clarify("Please confirm the requested breakdown.")
        if intent.aggregation == "trend" and not set(intent.groups) & {"day", "week", "month"}:
            raise Clarify("Which time interval do you want?")
        if top and intent.limit != limit:
            raise Clarify("Please confirm the ranking limit.")
        groups = intent.groups
        if intent.aggregation == "rank":
            rank = True
            direction, limit = intent.direction, intent.limit
        if intent.aggregation == "compare" and len(periods) != 2 and not groups:
            raise Clarify("Which two periods or groups should I compare?")
    if (
        re.search(r"\b(change|growth|compare|compared|difference|increase|decrease)\b", q)
        and len(periods) == 1
        and not groups
    ):
        raise Clarify("Only a single period was specified. Which two periods should I compare?")
    if len(set(metrics)) != len(metrics) or len(set(groups)) != len(groups):
        raise Clarify("Please specify distinct metrics and dimensions.")
    if rank and not groups:
        raise Clarify("What should I rank — cities, cuisines, campaigns or restaurants?")
    if not 1 <= limit <= 20 or len(groups) > 2 or len(metrics) > 5:
        raise Clarify("Choose up to 20 ranks, two dimensions and five metrics.")
    return Plan(metrics, groups, filters, periods, direction, limit, rank)
