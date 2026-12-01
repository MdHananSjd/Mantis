import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from mantis.agent import Answer, ask, build_agent, openai_planner, postgres_executor

from mantis.demo import SAMPLES, demo_planner

LOCAL_DSN = "postgresql://mantis_reader:mantis_local_reader@127.0.0.1:55432/mantis"


def configured_agent():
    provider = os.getenv("MANTIS_PROVIDER", "openai")
    if provider == "groq":
        key = os.getenv("GROQ_API_KEY")
        if not key:
            raise RuntimeError("Set GROQ_API_KEY to use the Groq planner.")
        planner = openai_planner(
            os.getenv("MANTIS_MODEL") or "openai/gpt-oss-20b",
            base_url="https://api.groq.com/openai/v1", api_key=key, schema_mode=True,
        )
    elif provider == "openai":
        planner = openai_planner(os.getenv("MANTIS_MODEL") or "gpt-4.1-mini", schema_mode=True)
    else:
        raise ValueError("MANTIS_PROVIDER must be openai or groq.")
    return build_agent(planner, postgres_executor(os.getenv("MANTIS_DATABASE_URL", LOCAL_DSN)))


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.demo = os.getenv("MANTIS_DEMO") == "1"
    if app.state.demo:
        execute = postgres_executor(os.getenv("MANTIS_DATABASE_URL", LOCAL_DSN))
        app.state.agent = build_agent(demo_planner, execute)
    else:
        app.state.agent = configured_agent()
    yield


app = FastAPI(title="Mantis", lifespan=lifespan)


class Question(BaseModel):
    question: str = Field(max_length=500)


@app.get("/healthz")
def health():
    return {"status": "ok"}


@app.post("/ask")
def query(body: Question, request: Request) -> Answer:
    return ask(request.app.state.agent, body.question)


@app.get("/workspace")
def workspace(request: Request):
    return {"demo": request.app.state.demo, "samples": list(SAMPLES)}


web_root = Path(__file__).resolve().parents[1] / "frontend" / "dist"
if (web_root / "index.html").is_file():
    app.mount("/", StaticFiles(directory=web_root, html=True), name="frontend")
