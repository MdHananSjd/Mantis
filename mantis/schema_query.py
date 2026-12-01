from typing import Literal

from psycopg.sql import Identifier
from pydantic import BaseModel, ConfigDict


class Filter(BaseModel):
    model_config = ConfigDict(extra="forbid")

    column: str
    operator: Literal["=", "!=", ">", ">=", "<", "<="]
    value: str


class SchemaPlan(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: Literal["query", "refuse", "clarify"]
    columns: list[str]
    aggregate: Literal["count", "sum", "avg", "min", "max"] | None
    measure: str | None
    filters: list[Filter]
    order_by: str | None
    direction: Literal["asc", "desc"]
    limit: int


ORDER_SCHEMA = """
analytics.orders has one row per synthetic order.
order_id (integer), ordered_on (date), channel (web/store/marketplace),
segment (consumer/business/wholesale), status (completed/pending/cancelled),
units (integer), gross_sales (numeric), refunded (numeric), net_revenue (numeric).
Gross sales are sum(quantity * unit_price) per order, and net revenue subtracts refunds.
"""

COLUMN_NAMES = frozenset((
    "order_id", "ordered_on", "channel", "segment", "status",
    "units", "gross_sales", "refunded", "net_revenue",
))
NUMERIC_COLUMNS = {"units", "gross_sales", "refunded", "net_revenue"}


def column(name: str) -> str:
    if name not in COLUMN_NAMES:
        raise ValueError("Unknown report column.")
    return Identifier(name).as_string()


def compile_schema_query(plan: SchemaPlan) -> tuple[str, tuple[str, ...]]:
    if len(plan.filters) > 12 or len(set(plan.columns)) != len(plan.columns):
        raise ValueError("Invalid filters or duplicate columns.")
    fields = [column(name) for name in plan.columns]
    if plan.aggregate == "count":
        fields.append("count(*) AS value")
    elif plan.aggregate:
        if plan.measure not in NUMERIC_COLUMNS:
            raise ValueError("Select a numeric measure.")
        fields.append(f"{plan.aggregate}({column(plan.measure)}) AS value")
    if not fields:
        raise ValueError("Select at least one report column.")

    query = "SELECT " + ", ".join(fields) + " FROM analytics.orders"
    if plan.filters:
        query += " WHERE " + " AND ".join(
            f"{column(item.column)} {item.operator} %s" for item in plan.filters
        )
    if plan.aggregate and plan.columns:
        query += " GROUP BY " + ", ".join(column(name) for name in plan.columns)

    if plan.aggregate and plan.order_by in {"value", plan.aggregate}:
        query += f" ORDER BY value {plan.direction}"
    elif plan.order_by in plan.columns:
        query += f" ORDER BY {column(plan.order_by)} {plan.direction}"
    elif plan.order_by is not None:
        raise ValueError("Sort by a selected column.")
    elif plan.columns:
        query += " ORDER BY " + ", ".join(column(name) for name in plan.columns)
    return query + f" LIMIT {min(max(plan.limit, 1), 100)}", tuple(
        item.value for item in plan.filters
    )
