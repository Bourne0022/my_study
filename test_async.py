import asyncio

import asyncpg

from core.config import get_database_config


async def test_db_connection():
    print("Starting async database connection test...")
    conn = None
    try:
        conn = await asyncpg.connect(**get_database_config(), timeout=5, command_timeout=10)
        print("Database connection succeeded.")

        sql = "SELECT country, indicator_name, indicator_value, report_date FROM macro_indicators LIMIT 3"
        print(f"Running SQL: {sql}")
        rows = await conn.fetch(sql)

        print(f"Fetched {len(rows)} rows:")
        for row in rows:
            print(dict(row))

    except Exception as e:
        print(f"Database test failed: {e}")
        raise
    finally:
        if conn:
            await conn.close()
            print("Connection closed.")


if __name__ == "__main__":
    asyncio.run(test_db_connection())
