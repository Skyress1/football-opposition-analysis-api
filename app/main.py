from fastapi import FastAPI

from app.api.routes import router
from app.core.logging import configure_logging

configure_logging()

app = FastAPI(
    title="Football Analysis MVP",
    version="0.1.0",
    description="StatsBomb Open Data based team profiling and opponent analysis reports.",
)
app.include_router(router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}

