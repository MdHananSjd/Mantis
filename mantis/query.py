from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, model_validator


class QueryPlan(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: Literal["query", "refuse", "clarify"]
    metric: Literal["order_count", "gross_sales", "net_revenue"] | None
    group_by: Literal["channel", "segment"] | None
    start_date: date | None
    end_date_exclusive: date | None

    @model_validator(mode="after")
    def check_plan(self):
        fields = (self.metric, self.group_by, self.start_date, self.end_date_exclusive)
        if self.action != "query" and any(value is not None for value in fields):
            raise ValueError("Non-query plans must have null query fields.")
        if self.action == "query" and self.metric is None:
            raise ValueError("Query plans require a metric.")
        if self.start_date and self.end_date_exclusive and self.start_date >= self.end_date_exclusive:
            raise ValueError("Date range must be increasing.")
        return self


METRICS = {
    "order_count": "count(*)",
    "gross_sales": "sum(gross_sales)",
    "net_revenue": "sum(net_revenue)",
}
DIMENSIONS = {"channel": "channel", "segment": "segment"}
MAX_ROWS = 100


def compile_query(plan: QueryPlan) -> tuple[str, tuple[date, ...]]:
    if plan.action != "query":
        raise ValueError("Only query plans can be compiled.")

    metric = METRICS[plan.metric]
    dimension = DIMENSIONS.get(plan.group_by)
    group_column = f"{dimension}, " if dimension else ""
    clauses = []
    params = []
    if plan.start_date:
        clauses.append("ordered_on >= %s")
        params.append(plan.start_date)
    if plan.end_date_exclusive:
        clauses.append("ordered_on < %s")
        params.append(plan.end_date_exclusive)

    query = f"SELECT {group_column}{metric} AS value FROM analytics.completed_orders"
    if clauses:
        query += " WHERE " + " AND ".join(clauses)
    if dimension:
        query += f" GROUP BY {dimension} ORDER BY {dimension}"
    query += f" LIMIT {MAX_ROWS}"
    return query, tuple(params)
