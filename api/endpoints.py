from __future__ import annotations

import json

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from services.analysis_service import stream_analysis_text
from services.nl2sql_service import process_nl2sql

router = APIRouter()


class ChatRequest(BaseModel):
    """Request body for the chat endpoint."""

    user_question: str = Field(..., min_length=1, description="User's natural-language question")


@router.post("/chat")
async def chat_with_data(payload: ChatRequest):
    result = await process_nl2sql(payload.user_question)
    return result


def _sse(event: str, data: dict | str) -> str:
    if not isinstance(data, str):
        data = json.dumps(data, ensure_ascii=False)
    return f"event: {event}\ndata: {data}\n\n"


@router.post("/chat/stream")
async def chat_with_stream(payload: ChatRequest):
    async def event_stream():
        result = await process_nl2sql(payload.user_question)
        if not result["success"]:
            yield _sse("error", {"message": result["error"], "sql": result.get("sql")})
            return

        yield _sse(
            "meta",
            {
                "question": result["question"],
                "sql": result["sql"],
                "data": result["data"],
            },
        )

        try:
            async for token in stream_analysis_text(
                question=payload.user_question,
                sql=result["sql"],
                data=result["data"],
            ):
                yield _sse("token", token)
        except Exception as exc:
            yield _sse("error", {"message": f"分析生成失败: {exc}"})
            return

        yield _sse("done", {"ok": True})

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream; charset=utf-8",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
