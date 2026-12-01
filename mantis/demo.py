import re
from calendar import month_name
from datetime import date, timedelta

from mantis.query import QueryPlan

SAMPLES = (
    "What was net revenue by channel in October 2026?",
    "What were gross sales by segment in October 2026?",
    "How many completed orders were placed in October 2026?",
)

MONTHS = {name.lower(): index for index, name in enumerate(month_name) if name}
METRIC_NAMES = {
    "net revenue": "net_revenue",
    "gross sales": "gross_sales",
    "order count": "order_count",
    "number of completed orders": "order_count",
    "completed orders": "order_count",
}
QUESTION = re.compile(
    r"(?:(?:what (?:was|were|is|are)|show(?: me)?|how many|count) (?:the )?)?"
    r"(?P<metric>net revenue|gross sales|order count|number of completed orders|completed orders)"
    r"(?: were placed)?"
    r"(?: (?:by|grouped by) (?:sales |customer )?(?P<group>channel|segment))?"
    r"(?: (?:in|for|during|on) (?P<period>[a-z]+(?: \d{4})?|\d{4}-\d{2}(?:-\d{2})?))?"
)


def demo_planner(question: str) -> QueryPlan:
    normalized = " ".join(question.lower().rstrip("?.! ").split())
    match = QUESTION.fullmatch(normalized)
    if match:
        try:
            start, end = date_bounds(match["period"])
        except (ValueError, OverflowError, KeyError):
            return QueryPlan(action="clarify", metric=None, group_by=None,
                             start_date=None, end_date_exclusive=None)
        return QueryPlan(action="query", metric=METRIC_NAMES[match["metric"]],
                         group_by=match["group"], start_date=start, end_date_exclusive=end)
    return QueryPlan(action="refuse", metric=None, group_by=None,
                     start_date=None, end_date_exclusive=None)


def date_bounds(period: str | None) -> tuple[date | None, date | None]:
    if period is None:
        return None, None
    if period[0].isalpha():
        month, year = period.split()
        start = date(int(year), MONTHS[month], 1)
    elif len(period) == 10:
        start = date.fromisoformat(period)
        return start, start + timedelta(days=1)
    else:
        start = date.fromisoformat(period + "-01")
    end = date(start.year + (start.month == 12), start.month % 12 + 1, 1)
    return start, end
