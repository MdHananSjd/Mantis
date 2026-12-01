from mantis.query import QueryPlan

SAMPLES = {
    "What was net revenue by channel in October 2026?": ("net_revenue", "channel"),
    "What were gross sales by segment in October 2026?": ("gross_sales", "segment"),
    "How many completed orders were placed in October 2026?": ("order_count", None),
}


def demo_planner(question: str) -> QueryPlan:
    selection = SAMPLES.get(question)
    if selection is None:
        return QueryPlan(action="refuse", metric=None, group_by=None,
                         start_date=None, end_date_exclusive=None)
    metric, group = selection
    return QueryPlan(action="query", metric=metric, group_by=group,
                     start_date="2026-10-01", end_date_exclusive="2026-11-01")
