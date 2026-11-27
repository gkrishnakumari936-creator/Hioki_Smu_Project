import sqlite3
import os
from datetime import datetime


# ============================================================
# DATABASE CONFIGURATION
# ============================================================

DATABASE_FILE = "measurements.db"


# ============================================================
# CREATE DATABASE AND TABLE
# ============================================================

def create_database():

    conn = sqlite3.connect(DATABASE_FILE)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS measurements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT,
            voltage REAL,
            frequency REAL,
            cs REAL,
            cp REAL
        )
    """)

    conn.commit()
    conn.close()


# ============================================================
# SAVE INSTRUMENT READING
# ============================================================

def save_reading(voltage, frequency, cs, cp):

    conn = sqlite3.connect(DATABASE_FILE)
    cursor = conn.cursor()

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")

    cursor.execute("""
        INSERT INTO measurements
        (timestamp, voltage, frequency, cs, cp)
        VALUES (?, ?, ?, ?, ?)
    """, (
        timestamp,
        voltage,
        frequency,
        cs,
        cp
    ))

    conn.commit()
    conn.close()


if __name__ == "__main__":
    create_database()
    print("Database created successfully.")