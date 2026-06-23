import sqlite3
import csv
from datetime import datetime

DB_PATH = "records.db"

def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                image_path TEXT,
                image_filename TEXT,
                user_query TEXT,
                raw_output TEXT,
                parsed_number TEXT,
                is_valid INTEGER,
                judgment TEXT,
                correct_number TEXT,
                notes TEXT,
                arrow_category TEXT DEFAULT '',
                arrow_size TEXT DEFAULT '',
                arrow_color TEXT DEFAULT '',
                has_ground_mark INTEGER DEFAULT 0
            )
        """)
        # migrate existing DB
        for col, typ in (("arrow_category","TEXT"), ("arrow_size","TEXT"),
                         ("arrow_color","TEXT"), ("has_ground_mark","INTEGER")):
            try:
                conn.execute(f"ALTER TABLE records ADD COLUMN {col} {typ} DEFAULT 0")
            except sqlite3.OperationalError:
                pass

def save_record(image_path, image_filename, user_query, raw_output, parsed_number, is_valid,
                judgment, correct_number, notes,
                arrow_category="", arrow_size="", arrow_color="", has_ground_mark=False):
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            INSERT INTO records (timestamp, image_path, image_filename, user_query, raw_output,
                parsed_number, is_valid, judgment, correct_number, notes,
                arrow_category, arrow_size, arrow_color, has_ground_mark)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), image_path, image_filename, user_query,
              raw_output, parsed_number, int(is_valid), judgment, correct_number, notes,
              arrow_category, arrow_size, arrow_color, int(has_ground_mark)))

def get_all_records():
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        return conn.execute("SELECT * FROM records ORDER BY id DESC").fetchall()

def export_csv(path):
    records = get_all_records()
    if not records:
        return 0
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=records[0].keys())
        writer.writeheader()
        writer.writerows([dict(r) for r in records])
    return len(records)
