# Mantis

Mantis is a natural-language analytics API for synthetic e-commerce data. Ask about completed order counts, gross sales, or net revenue, then inspect the SQL, bound parameters, and result rows behind the answer.

The prototype supports grouping by sales channel or customer segment and filtering by order date. Refunds are attributed to the original order date. The seed includes an order with multiple items and refunds to test for double counting.

## Quick start

You’ll need Python 3.12, [uv](https://docs.astral.sh/uv/), Docker Compose, and an OpenAI API key with access to a model that supports structured outputs.

```sh
uv sync --locked --python 3.12
docker compose up -d --wait postgres
export MANTIS_MODEL=gpt-4.1-mini
# Set OPENAI_API_KEY in your environment before starting the API.
uv run --locked uvicorn mantis.api:app
```

The API uses the restricted demo database role by default. Set `MANTIS_DATABASE_URL` to connect to another seeded database. Docker seeds the database when it initializes the volume.

Open the [interactive API docs](http://127.0.0.1:8000/docs) or send a request from another terminal.

```sh
curl -s http://127.0.0.1:8000/ask \
  -H 'Content-Type: application/json' \
  -d '{"question":"What was net revenue by channel in October 2026?"}'
```

For that question, the seeded result is **20.00 for store** and **57.00 for web**. Try asking for customer email addresses to exercise the refusal path, or ask for October sales without specifying a year to exercise clarification.

## How it works

1. **Plan.** LangChain's OpenAI integration converts the question into a typed plan with one supported metric, an optional grouping, and optional date bounds.
2. **Route.** LangGraph directs the plan to query execution, refusal, or clarification.
3. **Execute.** Python compiles approved metrics and dimensions into parameterized SQL. PostgreSQL runs it in a read-only transaction with a statement timeout. The application role can select from an analytics view that excludes customer emails and IDs.
4. **Answer.** The API formats the returned rows into a response and includes the SQL, parameters, and elapsed time.

## Tests and evaluations

Run the deterministic tests, including API tests with a stub planner.

```sh
uv run --locked pytest -q
```

With the demo database running, include the PostgreSQL integration checks for revenue totals and database permissions.

```sh
MANTIS_TEST_DATABASE_URL=postgresql://mantis_reader:mantis_local_reader@127.0.0.1:55432/mantis \
  uv run --locked pytest -q
```

With PostgreSQL running and the model environment variables set, run the 15-case live evaluation.

```sh
uv run --locked python -m mantis.eval datasets/ecommerce/evals.jsonl
```

The runner compares agent responses with labeled statuses and expected rows. It reports query correctness, clarification, and refusal separately and exits with a nonzero status when a case fails. The deterministic and database tests have passed. Live model results are pending.

## Repository guide

| Path | Contents |
| --- | --- |
| [mantis/](mantis/) | API, LangGraph workflow, SQL compiler, and eval runner |
| [datasets/ecommerce/](datasets/ecommerce/) | PostgreSQL schema, seed data, and labeled eval cases |
| [tests/](tests/) | Deterministic and PostgreSQL integration tests |
| [DEVELOPMENT.md](DEVELOPMENT.md) | Roadmap for observability, retrieval, and a second dataset |
