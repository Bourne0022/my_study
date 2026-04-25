# core/security.py
"""SQL 安全校验模块。"""


def is_safe_sql(sql: str) -> bool:
    """
    拦截潜在危险 SQL，仅允许只读查询。

    规则：
    1. SQL 不能为空，且必须以 SELECT 开头。
    2. 拒绝包含高危关键字（如 DROP/DELETE/UPDATE 等）。
    3. 拒绝多语句（出现分号），避免拼接注入扩大攻击面。
    """
    if not sql or not sql.strip():
        return False

    # 统一成大写，降低关键字匹配复杂度。
    sql_upper = sql.strip().upper()

    if not sql_upper.startswith("SELECT"):
        return False

    blacklist = [
        "DROP",
        "DELETE",
        "UPDATE",
        "INSERT",
        "ALTER",
        "TRUNCATE",
        "CREATE",
        "GRANT",
        "REVOKE",
        "EXEC",
        "MERGE",
        "CALL",
    ]

    if any(keyword in sql_upper for keyword in blacklist):
        return False

    # 禁止一次执行多条 SQL（简单且有效的第一层防护）。
    if ";" in sql_upper:
        return False

    return True
