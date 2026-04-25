"""Create the demo table and seed sample macro indicator data."""

from __future__ import annotations

import sys
from pathlib import Path

import psycopg2
from psycopg2.extras import execute_values

# Allow `python scripts/seed_data.py` from the project root.
if __name__ == "__main__" and __package__ is None:
    sys.path.append(str(Path(__file__).resolve().parents[1]))

from core.config import get_database_config


CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS macro_indicators (
    id SERIAL PRIMARY KEY,
    country TEXT NOT NULL,
    indicator_name TEXT NOT NULL,
    indicator_value NUMERIC(12, 4) NOT NULL,
    report_date DATE NOT NULL,
    UNIQUE (country, indicator_name, report_date)
);
"""

UPSERT_SQL = """
INSERT INTO macro_indicators (country, indicator_name, indicator_value, report_date)
VALUES %s
ON CONFLICT (country, indicator_name, report_date)
DO UPDATE SET indicator_value = EXCLUDED.indicator_value;
"""

MACRO_DATA = [
    ("USA", "CPI", 3.4, "2024-03-01"),
    ("China", "CPI", 0.1, "2024-03-01"),
]


def seed_data() -> None:
    conn = psycopg2.connect(**get_database_config())
    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(CREATE_TABLE_SQL)
                execute_values(cur, UPSERT_SQL, MACRO_DATA)
                print(f"Seeded {len(MACRO_DATA)} macro indicator rows.")
    finally:
        conn.close()


if __name__ == "__main__":
    seed_data()
