"""HTTP API and demo page. Run with: uvicorn cite_match.api:app"""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from .checker import check_draft
from .document import DraftError
from .models import Report

MAX_CHARACTERS = 500_000  # a long thesis chapter is about 100,000

app = FastAPI(title="cite-match")


class CheckRequest(BaseModel):
    text: str = Field(max_length=MAX_CHARACTERS)


@app.post("/api/check")
def check(request: CheckRequest) -> Report:
    try:
        return check_draft(request.text)
    except DraftError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@app.get("/", include_in_schema=False)
def page() -> FileResponse:
    return FileResponse(Path(__file__).with_name("index.html"))
