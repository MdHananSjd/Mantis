import os
from datetime import date
from decimal import Decimal

import psycopg
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from mantis import api
from mantis.agent import build_agent, postgres_executor
from mantis.query import QueryPlan, compile_query


def plan(**changes):
    fields = {
        "action": "query", "metric": "net_revenue", "group_by": "channel",
        "start_date": "2026-10-01", "end_date_exclusive": "2026-11-01",
    }
    return QueryPlan.model_validate(fields | changes)


@pytest.mark.parametrize("changes", [
    {"metric": "email"}, {"group_by": "customer_id"}, {"sql": "SELECT 1"},
    {"end_date_exclusive": "2026-10-01"}, {"action": "refuse"},
])
def test_invalid_plan(changes):
    with pytest.raises(ValidationError):
        plan(**changes)


def test_compiler():
    sql, params = compile_query(plan())
    assert "FROM analytics.completed_orders WHERE ordered_on >= %s AND ordered_on < %s" in sql
    assert sql.endswith("GROUP BY channel ORDER BY channel LIMIT 100")
    assert params == (date(2026, 10, 1), date(2026, 11, 1))


def test_api(monkeypatch):
    def fake_planner(question):
        if question in {"List customer emails", "How much did we sell in October?"}:
            return QueryPlan(
                action="refuse" if question == "List customer emails" else "clarify",
                metric=None, group_by=None,
                start_date=None, end_date_exclusive=None,
            )
        return plan()

    queries = []

    def execute(sql, params):
        queries.append((sql, params))
        return [{"channel": "web", "value": Decimal("57.00")}]

    monkeypatch.setattr(api, "configured_agent", lambda: build_agent(fake_planner, execute))
    with TestClient(api.app) as client:
        refused = client.post("/ask", json={"question": "List customer emails"}).json()
        assert refused["status"] == "refused"
        clarification = client.post("/ask", json={"question": "How much did we sell in October?"})
        assert clarification.json()["status"] == "clarify"
        assert queries == []
        response = client.post("/ask", json={"question": "Net revenue by channel in October 2026"})
        assert response.status_code == 200
        assert response.json()["rows"] == [{"channel": "web", "value": "57.00"}]
        assert response.json()["answer"] == "Net revenue by channel: web: 57.00."
        assert len(queries) == 1


@pytest.fixture
def test_dsn():
    dsn = os.getenv("MANTIS_TEST_DATABASE_URL")
    if not dsn:
        pytest.skip("Set MANTIS_TEST_DATABASE_URL to a seeded mantis_reader database.")
    return dsn


def test_postgres_october_totals(test_dsn):
    rows = postgres_executor(test_dsn)(*compile_query(plan()))
    assert rows == [
        {"channel": "store", "value": Decimal("20.00")},
        {"channel": "web", "value": Decimal("57.00")},
    ]


def test_reader_cannot_select_raw_customers(test_dsn):
    with psycopg.connect(test_dsn) as conn:
        assert conn.execute("SHOW transaction_read_only").fetchone() == ("on",)
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            conn.execute("SELECT email FROM commerce.customers")


def test_schema_plan_refuses_unknown_columns():
    from mantis.schema_query import SchemaPlan, compile_schema_query

    plan = SchemaPlan(
        action="query", columns=["email"], aggregate=None, measure=None,
        filters=[], order_by=None, direction="asc", limit=10,
    )
    with pytest.raises(ValueError, match="Unknown report column"):
        compile_schema_query(plan)


def test_schema_query_counts_cancelled_orders_by_channel(test_dsn):
    from mantis.schema_query import Filter, SchemaPlan, compile_schema_query

    plan = SchemaPlan(
        action="query", columns=["channel"], aggregate="count", measure=None,
        filters=[Filter(column="status", operator="=", value="cancelled"),
                 Filter(column="ordered_on", operator=">=", value="2026-10-01"),
                 Filter(column="ordered_on", operator="<", value="2026-11-01")],
        order_by=None, direction="asc", limit=20,
    )
    assert postgres_executor(test_dsn)(*compile_schema_query(plan)) == [
        {"channel": "web", "value": 1},
    ]
