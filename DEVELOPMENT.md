# Mantis development plan

## 1. Demo-ready baseline

Build a small synthetic PostgreSQL dataset and a restricted database role. Implement a FastAPI endpoint and a LangGraph workflow that turns questions into typed aggregate plans, runs the queries, and returns row-grounded answers. Use an order with multiple items and refunds to test revenue calculations.

The first version uses a fixed catalog and a deterministic SQL compiler. This keeps query capabilities explicit and makes the safety boundary straightforward to test. Dates are bound parameters. Raw customer data remains in a schema the application role cannot read.

**Exit criteria** — Run an aggregate, a clarification, and a refusal through the API. Verify date boundaries, expected totals, and restricted data access against PostgreSQL. Run the live-model suite and publish measured results only after collecting them.

## 2. Evaluation and observability

Grow the independent eval fixture with paraphrases, unsupported requests, ambiguous dates, empty results, and false-refusal cases. Track accuracy, refusal and clarification rates, and p50/p95 latency. Record model and Git revision for each run. Store sanitized run metadata in an operations schema with its own database role. Add CI for the deterministic tests, then add an opt-in live smoke suite.

**Exit criteria** — Reproduce a baseline from a fresh checkout. Distinguish execution mismatches, planning failures, and unexpected refusals in the results.

## 3. Retrieval and a second dataset

Move metric and dimension definitions into dataset catalogs. Add pgvector retrieval over metric descriptions, schema context, and curated examples. Preserve the typed execution boundary as the catalog grows. Evaluate fixed context and retrieved context on the same held-out questions. Use a second synthetic dataset, such as appointment-volume analytics, to test portability without real patient records.

**Exit criteria** — Load and evaluate both datasets. Report where retrieval helps and where it introduces misses. Keep curated examples disjoint from held-out evals.

## 4. Portfolio demo

Add a compact run view for SQL, results, latency, and failures. Record a short demo covering a correct query, a refused request, and a failure found through evaluation. Update the README and résumé with reproducible results.

**Exit criteria** — A reviewer can understand the architecture, reproduce the demo, and trace each numerical résumé claim to a measured run.
