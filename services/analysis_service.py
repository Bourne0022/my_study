"""Streaming analysis service for query results."""

from __future__ import annotations

import json

from openai import AsyncOpenAI

from core.config import get_llm_config
from core.prompts import ANALYSIS_SYSTEM_PROMPT, build_analysis_user_prompt


async def stream_analysis_text(question: str, sql: str, data: list[dict]):
    """Stream model-generated analysis text for already queried data."""
    llm_config = get_llm_config()
    if not llm_config["api_key"]:
        raise RuntimeError("OPENAI_API_KEY is not configured.")

    client = AsyncOpenAI(
        api_key=llm_config["api_key"],
        base_url=llm_config["base_url"],
    )
    data_json = json.dumps(data, ensure_ascii=False, indent=2)

    stream = await client.chat.completions.create(
        model=llm_config["model"],
        messages=[
            {"role": "system", "content": ANALYSIS_SYSTEM_PROMPT},
            {
                "role": "user",
                "content": build_analysis_user_prompt(
                    question=question,
                    sql=sql,
                    data_json=data_json,
                ),
            },
        ],
        temperature=0.3,
        stream=True,
    )

    async for chunk in stream:
        if not chunk.choices:
            continue

        text = chunk.choices[0].delta.content
        if not text:
            continue

        for char in text:
            yield char
