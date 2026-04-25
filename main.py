"""FastAPI application entry point."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.endpoints import router as api_router


# Start with: uvicorn main:app --reload
app = FastAPI(title="NL2SQL Finance API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5173",
        "http://localhost:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api", tags=["nl2sql"])


@app.get("/")
def health_check() -> dict:
    """Health check endpoint."""
    return {"status": "ok", "message": "NL2SQL service is running."}
