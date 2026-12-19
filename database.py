"""
PostgreSQL connection and SQL operations using Psycopg 3 and python-dotenv.

Every query uses parameterized placeholders (%s) so user input is NEVER
glued into SQL strings. This prevents SQL injection bugs and attacks.
"""

import os
from pathlib import Path
from typing import Any, Dict, List, Optional

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row

# Load variables from the .env file located next to database.py.
ENV_PATH = Path(__file__).resolve().parent / ".env"
load_dotenv(dotenv_path=ENV_PATH)

# Strict allowlists for dynamic SQL identifiers (safe ORDER BY and PATCH updates).
ALLOWED_SORT_COLUMNS = {
    "id": "id",
    "username": "username",
    "age": "age",
    "gender": "gender",
}
ALLOWED_SORT_ORDERS = {
    "asc": "ASC",
    "desc": "DESC",
}
ALLOWED_MATCH_MODES = {
    "and": " AND ",
    "or": " OR ",
}
ALLOWED_UPDATE_FIELDS = {"username", "age", "gender"}


def get_connection() -> psycopg.Connection:
    """Open and return a connection to PostgreSQL using values from .env."""
    host = os.getenv("DB_HOST", "localhost")
    port = os.getenv("DB_PORT", "5432")
    dbname = os.getenv("DB_NAME", "practice_db")
    user = os.getenv("DB_USER", "postgres")
    password = os.getenv("DB_PASSWORD")

    if not password or password == "YOUR_POSTGRES_PASSWORD":
        raise ValueError(
            "Database password is not configured. Open .env and replace "
            "YOUR_POSTGRES_PASSWORD with your actual PostgreSQL password."
        )

    # dict_row returns rows as Python dictionaries:
    # {"id": 1, "username": "KXN", "age": 25, "gender": "M"}
    return psycopg.connect(
        host=host,
        port=port,
        dbname=dbname,
        user=user,
        password=password,
        row_factory=dict_row,
    )


def insert_user(username: str, age: Optional[int], gender: Optional[str]) -> Dict[str, Any]:
    """SQL Operation: INSERT INTO ... RETURNING"""
    query = """
        INSERT INTO users (username, age, gender)
        VALUES (%s, %s, %s)
        RETURNING id, username, age, gender;
    """
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (username, age, gender))
            return cur.fetchone()


def get_users(
    gender: Optional[str] = None,
    min_age: Optional[int] = None,
    max_age: Optional[int] = None,
    match: str = "and",
    sort_by: str = "id",
    order: str = "asc",
    limit: Optional[int] = None,
) -> List[Dict[str, Any]]:
    """
    SQL Operations: SELECT, WHERE, AND, OR, ORDER BY, and LIMIT.

    Examples:
    - All users:             get_users()
    - WHERE gender='F':      get_users(gender="F")
    - WHERE with AND:        get_users(gender="M", min_age=25, match="and")
    - WHERE with OR:         get_users(gender="M", max_age=21, match="or")
    - ORDER BY age DESC:     get_users(sort_by="age", order="desc")
    - LIMIT 2:               get_users(limit=2)
    """
    if sort_by not in ALLOWED_SORT_COLUMNS:
        raise ValueError(f"Invalid sort_by column: {sort_by}")
    if order not in ALLOWED_SORT_ORDERS:
        raise ValueError(f"Invalid sort order: {order}")
    if match not in ALLOWED_MATCH_MODES:
        raise ValueError(f"Invalid match mode: {match}")

    conditions: List[str] = []
    params: List[Any] = []

    if gender is not None:
        conditions.append("gender = %s")
        params.append(gender)
    if min_age is not None:
        conditions.append("age >= %s")
        params.append(min_age)
    if max_age is not None:
        conditions.append("age <= %s")
        params.append(max_age)

    query = "SELECT id, username, age, gender FROM users"

    if conditions:
        joiner = ALLOWED_MATCH_MODES[match]
        query += " WHERE " + joiner.join(conditions)

    query += f" ORDER BY {ALLOWED_SORT_COLUMNS[sort_by]} {ALLOWED_SORT_ORDERS[order]}"

    if limit is not None:
        query += " LIMIT %s"
        params.append(limit)

    query += ";"

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, params)
            return cur.fetchall()


def get_user_by_id(user_id: int) -> Optional[Dict[str, Any]]:
    """SQL Operations: SELECT with WHERE id = %s"""
    query = """
        SELECT id, username, age, gender
        FROM users
        WHERE id = %s;
    """
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (user_id,))
            return cur.fetchone()


def update_user_full(
    user_id: int,
    username: str,
    age: Optional[int],
    gender: Optional[str],
) -> Optional[Dict[str, Any]]:
    """SQL Operation: UPDATE (replaces all editable columns for PUT)."""
    query = """
        UPDATE users
        SET username = %s, age = %s, gender = %s
        WHERE id = %s
        RETURNING id, username, age, gender;
    """
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (username, age, gender, user_id))
            return cur.fetchone()


def update_user_partial(user_id: int, fields: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """SQL Operation: UPDATE (changes only the provided columns for PATCH)."""
    safe_fields = {
        key: value for key, value in fields.items() if key in ALLOWED_UPDATE_FIELDS
    }
    if not safe_fields:
        return None

    set_clause = ", ".join(f"{column} = %s" for column in safe_fields)
    params = list(safe_fields.values()) + [user_id]
    query = f"""
        UPDATE users
        SET {set_clause}
        WHERE id = %s
        RETURNING id, username, age, gender;
    """
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, params)
            return cur.fetchone()


def delete_user(user_id: int) -> Optional[Dict[str, Any]]:
    """SQL Operation: DELETE FROM users WHERE id = %s RETURNING ..."""
    query = """
        DELETE FROM users
        WHERE id = %s
        RETURNING id, username, age, gender;
    """
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query, (user_id,))
            return cur.fetchone()


def count_users() -> int:
    """SQL Operation: COUNT(*)"""
    query = "SELECT COUNT(*) AS total_users FROM users;"
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(query)
            row = cur.fetchone()
            return row["total_users"]


def test_connection() -> Dict[str, Any]:
    """Read-only check to verify PostgreSQL connection and the users table."""
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT current_database() AS database_name;")
            db_info = cur.fetchone()
            cur.execute("SELECT COUNT(*) AS total_users FROM users;")
            count_info = cur.fetchone()
            return {
                "database": db_info["database_name"],
                "total_users": count_info["total_users"],
            }


if __name__ == "__main__":
    try:
        result = test_connection()
        print(
            f"Connected successfully to '{result['database']}'. "
            f"Existing rows in 'users': {result['total_users']}."
        )
    except ValueError as err:
        print(f"Configuration error: {err}")
    except psycopg.OperationalError as err:
        print(f"PostgreSQL connection failed: {err}")
    except psycopg.Error as err:
        print(f"Database error: {err}")
