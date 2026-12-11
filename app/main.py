from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import Base, engine
from .routers import events, participants, registrations


app = FastAPI(
    title="Event Manager API",
    description="A teaching project for Git, Docker and CI/CD",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)


app.include_router(events.router)
app.include_router(participants.router)
app.include_router(registrations.router)


@app.get("/")
def root():
    return {
        "message": "Welcome to Event Manager API"
    }

# --- Lab 9: observability ---------------------------------------------------
import os  # noqa: E402

from prometheus_fastapi_instrumentator import Instrumentator  # noqa: E402

Instrumentator(
    should_group_status_codes=False,
    should_ignore_untemplated=True,
    should_respect_env_var=True,
).instrument(app).expose(app, endpoint="/metrics")

if os.getenv("ENABLE_FAULT_INJECTION", "false").lower() == "true":

    @app.get("/debug/error", include_in_schema=False)
    def debug_error():
        raise RuntimeError("Injected failure for the Lab 9 incident drill")
