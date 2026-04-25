# NL2SQL Finance API

This is a small FastAPI service that maps finance-related natural-language questions to safe read-only SQL, then queries PostgreSQL.

## Run

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe .\scripts\seed_data.py

# Create .env from .env.example, then fill in your real API key.

.\.venv\Scripts\uvicorn.exe main:app --reload
```

Open:

- API docs: http://127.0.0.1:8000/docs
- Health check: http://127.0.0.1:8000/

## Configuration

Database settings are read from environment variables and fall back to the VM database used during local study:

```powershell
$env:DB_NAME = "nl2sql_finance"
$env:DB_USER = "postgres"
$env:DB_PASSWORD = "postgres"
$env:DB_HOST = "192.168.44.44"
$env:DB_PORT = "5432"
```

LLM settings:

```powershell
OPENAI_API_KEY=your-api-key
OPENAI_BASE_URL=https://api.siliconflow.cn/v1
OPENAI_MODEL=deepseek-ai/DeepSeek-V3
```

The code also accepts `SILICONFLOW_API_KEY`, `SILICONFLOW_BASE_URL`, and
`SILICONFLOW_MODEL` if you prefer provider-specific names.

## Structure

- `main.py`: FastAPI app setup and route registration.
- `api/endpoints.py`: HTTP request models and `/api/chat` route.
- `services/nl2sql_service.py`: natural-language to SQL mapping, SQL safety check, PostgreSQL query execution.
- `core/security.py`: read-only SQL guard.
- `core/config.py`: shared database configuration.
- `core/prompts.py`: SQL-generation prompt templates.
- `scripts/seed_data.py`: table creation and sample data seeding.
- `test_async.py`: direct async database smoke test.
