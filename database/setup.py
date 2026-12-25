"""Creates the database, sample counselors and the first admin. Safe to run again: it never changes existing data."""
import getpass
import os
import re
import sys
from pathlib import Path

import mysql.connector

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "backend" / "app"))
import db
from sample_counselors import COUNSELORS
from security import hash_password

TIME_BLOCKS = ["Weekday Morning", "Weekday Afternoon", "Weekday Evening", "Weekend"]


def create_tables():
    name = os.environ.get("DB_NAME", "ccms_db")
    conn = mysql.connector.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        port=int(os.environ.get("DB_PORT", "3306")),
        user=os.environ.get("DB_USER", "root"),
        password=os.environ.get("DB_PASSWORD", ""),
    )
    cursor = conn.cursor()
    cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{name}` CHARACTER SET utf8mb4")
    cursor.execute(f"USE `{name}`")
    for statement in re.split(r";\s*\n", (HERE / "schema.sql").read_text(encoding="utf-8")):
        if statement.strip():
            cursor.execute(statement)
    cursor.close()
    conn.close()
    print(f"Database {name} is ready.")


def add_sample_counselors():
    if db.load_counselors():
        print("Counselors already exist, no samples added.")
        return
    for i, counselor in enumerate(COUNSELORS):
        blocks = [TIME_BLOCKS[i % 4], TIME_BLOCKS[(i + 1) % 4], TIME_BLOCKS[(i + 2) % 4]]
        db.add_counselor(**counselor, availability=blocks)
    print(f"Added {len(COUNSELORS)} sample counselors.")


def add_admin():
    conn = db.get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT 1 FROM tbl_user WHERE role='admin' LIMIT 1")
    if cursor.fetchone():
        print("An admin already exists.")
    else:
        email = os.environ.get("ADMIN_EMAIL") or input("Admin email: ").strip()
        password = os.environ.get("ADMIN_PASSWORD") or getpass.getpass("Admin password: ").strip()
        if not email or not password:
            sys.exit("Email and password cannot be empty. Please run this again.")
        cursor.execute(
            "INSERT INTO tbl_user (email, password_hash, role) VALUES (%s, %s, 'admin')",
            (email, hash_password(password)),
        )
        conn.commit()
        print(f"Admin {email} created.")
    cursor.close()
    conn.close()


if __name__ == "__main__":
    create_tables()
    add_sample_counselors()
    add_admin()
