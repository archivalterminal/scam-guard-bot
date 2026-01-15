import os
import psycopg2
from datetime import date

DATABASE_URL = os.getenv("DATABASE_URL")

def get_conn():
    return psycopg2.connect(DATABASE_URL)

def init_db():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id BIGINT PRIMARY KEY,
                checks_today INT DEFAULT 0,
                last_check DATE,
                is_pro BOOLEAN DEFAULT FALSE
            );
            """)
            conn.commit()

def can_check(user_id: int):
    today = date.today()
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT checks_today, last_check, is_pro FROM users WHERE user_id=%s", (user_id,))
            row = cur.fetchone()

            if not row:
                cur.execute(
                    "INSERT INTO users (user_id, checks_today, last_check) VALUES (%s, 0, %s)",
                    (user_id, today)
                )
                conn.commit()
                return True, False

            checks_today, last_check, is_pro = row

            if is_pro:
                return True, True

            if last_check != today:
                cur.execute(
                    "UPDATE users SET checks_today=0, last_check=%s WHERE user_id=%s",
                    (today, user_id)
                )
                conn.commit()
                return True, False

            if checks_today >= 3:
                return False, False

            return True, False

def register_check(user_id: int):
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE users SET checks_today = checks_today + 1 WHERE user_id=%s",
                (user_id,)
            )
            conn.commit()
