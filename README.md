# Mantis

Mantis is a natural-language analytics API for synthetic e-commerce data. Ask about completed order counts, gross sales, or net revenue, then inspect the SQL, bound parameters, and result rows behind the answer.

In model mode, Mantis can list, filter, group, and rank orders using a schema description of the read-only `analytics.orders` view. Try “Which channel had the most cancelled orders?” or “List the five biggest refunds.” Refunds are attributed to the original order date. The seed includes an order with multiple items and refunds to test for double counting.

## Run with Docker Compose

Start Docker Desktop, then run:

```sh
docker compose up -d --build --wait
docker compose ps
```

Open [Mantis](http://127.0.0.1:8080). The app container serves React and FastAPI on one origin. It connects to the PostgreSQL container at `postgres:5432`. Compose starts in local mode, which accepts supported questions without an API key.

To enable OpenAI mode, export `OPENAI_API_KEY` in your shell, then run:

```sh
MANTIS_DEMO=0 MANTIS_MODEL=gpt-4.1-mini docker compose up -d --wait app
```

Use `docker compose logs -f app postgres` to inspect startup and requests. Set `MANTIS_PORT` to change the default host port of 8080. `docker compose down` stops the services and preserves the database volume.

### Use Groq for free-form questions

In zsh, enter your Groq key at the hidden prompt and rebuild the app:

```zsh
read -rs 'GROQ_API_KEY?Paste your Groq API key: '
echo
export GROQ_API_KEY
MANTIS_DEMO=0 MANTIS_PROVIDER=groq MANTIS_MODEL=openai/gpt-oss-20b \
  docker compose up -d --build --wait app
```

Refresh the app on port 8080. The Groq key stays in the backend container environment. To run the live eval from the host with the same key, use `MANTIS_PROVIDER=groq MANTIS_MODEL=openai/gpt-oss-20b uv run --locked python -m mantis.eval datasets/ecommerce/evals.jsonl`.

### Deploy the app image

Build the same image with `docker build -t mantis-app .`. Configure the deployment platform to route traffic to container port 8000 and use `GET /healthz` for process health. Supply `MANTIS_DATABASE_URL` with a restricted PostgreSQL connection through the platform’s runtime configuration. Provision the database schema and reader grants separately. The local Compose initialization script contains synthetic fixtures and local credentials.

Set `MANTIS_DEMO=1` for the local planner, or configure `MANTIS_MODEL` and inject `OPENAI_API_KEY` through the platform’s secret settings for OpenAI mode.

## Run directly on your machine

You’ll need Python 3.12, [uv](https://docs.astral.sh/uv/), Node.js 22.12 or newer, and Docker Compose. Start Docker Desktop before running these commands.

```sh
uv sync --locked --python 3.12
docker compose up -d --wait postgres
npm ci --prefix frontend
npm run build --prefix frontend
MANTIS_DEMO=1 uv run --locked uvicorn mantis.api:app
```

Open [Mantis](http://127.0.0.1:8000) and type a question or choose an example. Local mode supports completed orders, gross sales, and net revenue, optionally followed by a grouping and a month or ISO date. It queries PostgreSQL without an API key. Net revenue by channel in October 2026 returns **20.00 for store** and **57.00 for web**. The UI displays the answer, result table, SQL, bound parameters, and elapsed time.

For OpenAI-powered question interpretation, stop the demo server, set `OPENAI_API_KEY` in your environment, and run the server in model mode.

```sh
MANTIS_MODEL=gpt-4.1-mini uv run --locked uvicorn mantis.api:app
```

FastAPI serves the built React files and the API on the same origin. Rebuild the frontend after editing its source. The [API reference](http://127.0.0.1:8000/docs) also exposes `POST /ask`.

### PostgreSQL startup

If Compose reports a missing Docker socket, open Docker Desktop and wait for its engine to finish starting. Check the engine with `docker info`. If the first startup is slow, run `docker compose --progress plain pull postgres` to inspect the image download, then retry `docker compose up -d --wait postgres`. Check service health with `docker compose ps` and initialization logs with `docker compose logs postgres`.

PostgreSQL loads the seed scripts when it initializes the volume. For an existing Compose volume, apply the additive seed once:

```sh
docker compose exec -T postgres psql -v ON_ERROR_STOP=1 -U mantis_admin -d mantis < datasets/ecommerce/expand.sql
```

The script can be rerun and preserves existing rows. Mantis connects on port 55432 by default. Set `MANTIS_DATABASE_URL` to use another seeded database.

## How it works

1. **Plan.** The configured model receives the exposed order schema and returns a typed report plan with selected columns, filters, grouping, sorting, and an optional aggregate.
2. **Route.** LangGraph directs the plan to query execution, refusal, or clarification.
3. **Execute.** Python validates report columns and operators and compiles the plan into parameterized SQL. PostgreSQL runs it in a read-only transaction with a statement timeout. The application role can select from an analytics view that excludes customer emails and IDs.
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
| [frontend/](frontend/) | React analytics workspace |
| [mantis/](mantis/) | API, LangGraph workflow, SQL compiler, and eval runner |
| [datasets/ecommerce/](datasets/ecommerce/) | PostgreSQL schema, seed data, and labeled eval cases |
| [tests/](tests/) | Deterministic and PostgreSQL integration tests |
| [DEVELOPMENT.md](DEVELOPMENT.md) | Roadmap for observability, retrieval, and a second dataset |
