"""NL2SQL service layer."""

from __future__ import annotations

import asyncio
import json
import re
import sys
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

import asyncpg
from openai import APIError, AsyncOpenAI

# Allow `python services/nl2sql_service.py` during local debugging.
if __name__ == "__main__" and __package__ is None:
    sys.path.append(str(Path(__file__).resolve().parents[1]))

from core.config import get_database_config, get_llm_config
from core.prompts import NL2SQL_SYSTEM_PROMPT, build_nl2sql_user_prompt
from core.security import is_safe_sql


async def _generate_sql_from_question(question: str) -> str:
    """Ask an OpenAI-compatible model to generate a PostgreSQL SELECT query."""
    llm_config = get_llm_config()
    if not llm_config["api_key"]:
        raise RuntimeError(
            "OPENAI_API_KEY is not configured. Set OPENAI_API_KEY, and optionally "
            "OPENAI_BASE_URL / OPENAI_MODEL, before using NL2SQL generation."
        )

    client = AsyncOpenAI(
        api_key=llm_config["api_key"],
        base_url=llm_config["base_url"],
    )
    response = await client.chat.completions.create(
        model=llm_config["model"],
        messages=[
            {"role": "system", "content": NL2SQL_SYSTEM_PROMPT},
            {"role": "user", "content": build_nl2sql_user_prompt(question)},
        ],
        temperature=0,
    )
    content = response.choices[0].message.content
    if not content:
        raise RuntimeError("The model returned an empty SQL response.")
    return content


def _clean_sql(sql: str) -> str:
    """Remove common Markdown wrappers and harmless trailing semicolons."""
    text = (sql or "").strip()

    block_match = re.match(
        r"^```(?:sql)?\s*([\s\S]*?)\s*```$", text, flags=re.IGNORECASE
    )
    if block_match:
        text = block_match.group(1).strip()

    text = re.sub(r"^`+|`+$", "", text).strip()
    text = re.sub(r";\s*$", "", text).strip()
    return text


def _json_safe(value):
    if isinstance(value, Decimal):
        return str(value)
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    return value


def _record_to_dict(row: asyncpg.Record) -> dict:
    return {key: _json_safe(value) for key, value in dict(row).items()}


async def process_nl2sql(user_question: str) -> dict:
    """Generate safe SQL, execute it, and return JSON-serializable data."""
    if not user_question or not user_question.strip():
        return {
            "success": False,
            "error": "问题不能为空",
            "sql": None,
            "data": [],
        }

    try:
        raw_sql = await _generate_sql_from_question(user_question)
        sql = _clean_sql(raw_sql)
    except (APIError, RuntimeError) as exc:
        return {
            "success": False,
            "error": f"SQL 生成失败: {exc}",
            "sql": None,
            "data": [],
        }

    if not is_safe_sql(sql):
        return {
            "success": False,
            "error": "生成的 SQL 未通过安全校验",
            "sql": sql,
            "data": [],
        }

    try:
        conn = await asyncpg.connect(
            **get_database_config(), timeout=5, command_timeout=10
        )

        try:
            rows = await conn.fetch(sql)
            data = [_record_to_dict(row) for row in rows]
        finally:
            await conn.close()
    except asyncpg.exceptions.UndefinedColumnError:
        return {
            "success": False,
            "error": "生成的 SQL 包含不存在的数据字段，请换一种问法。",
            "sql": sql,
            "data": [],
        }
    except asyncpg.exceptions.PostgresSyntaxError:
        return {
            "success": False,
            "error": "生成的 SQL 语法有误，无法执行。",
            "sql": sql,
            "data": [],
        }
    except asyncpg.exceptions.UndefinedTableError:
        return {
            "success": False,
            "error": "目标数据表不存在，请先运行 scripts/seed_data.py 初始化。",
            "sql": sql,
            "data": [],
        }
    except Exception as exc:
        return {
            "success": False,
            "error": f"系统异常: {exc}",
            "sql": sql,
            "data": [],
        }

    return {
        "success": True,
        "question": user_question,
        "sql": sql,
        "data": data,
        "message": "已完成 LLM SQL 生成、安全校验与数据库查询流程。",
    }


async def manual_test():
    print("Starting local NL2SQL test...")
    question = "帮我查一下美国最新的 CPI 数据"

    result = await process_nl2sql(question)

    print(json.dumps(result, indent=2, ensure_ascii=False, default=str))


if __name__ == "__main__":
    asyncio.run(manual_test())
