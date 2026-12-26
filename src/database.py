import sqlite3
from typing import Any
from src.config import DB_PATH


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS sensor_readings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                device_id TEXT NOT NULL,
                room_id TEXT NOT NULL,
                temperature REAL NOT NULL,
                humidity REAL NOT NULL,
                light REAL NOT NULL,
                co2 REAL NOT NULL,
                pir_motion INTEGER NOT NULL,
                scheduled_class INTEGER NOT NULL,
                predicted_occupancy INTEGER NOT NULL,
                occupancy_probability REAL NOT NULL,
                hvac_action TEXT NOT NULL
            )
            """
        )
        conn.commit()


def insert_reading(record: dict[str, Any]) -> int:
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO sensor_readings (
                timestamp, device_id, room_id, temperature, humidity,
                light, co2, pir_motion, scheduled_class,
                predicted_occupancy, occupancy_probability, hvac_action
            ) VALUES (
                :timestamp, :device_id, :room_id, :temperature, :humidity,
                :light, :co2, :pir_motion, :scheduled_class,
                :predicted_occupancy, :occupancy_probability, :hvac_action
            )
            """,
            record,
        )
        conn.commit()
        return int(cursor.lastrowid)


def fetch_recent_readings(limit: int = 100, room_id: str | None = None) -> list[dict[str, Any]]:
    query = "SELECT * FROM sensor_readings"
    params: list[Any] = []
    if room_id:
        query += " WHERE room_id = ?"
        params.append(room_id)
    query += " ORDER BY id DESC LIMIT ?"
    params.append(limit)

    with get_connection() as conn:
        rows = conn.execute(query, params).fetchall()
    return [dict(row) for row in reversed(rows)]