import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent.parent.parent / "data" / "township_trust.db"
SCHEMA_PATH = Path(__file__).parent / "schema.sql"


def get_connection():
    """Get a database connection with row factory."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def migrate_db():
    """Run migrations for existing databases."""
    conn = get_connection()
    cursor = conn.cursor()

    # Get existing columns in trust_scores
    cursor.execute("PRAGMA table_info(trust_scores)")
    existing_columns = {row[1] for row in cursor.fetchall()}

    # New constitutional score columns to add
    new_columns = [
        ("constitutional_score", "DECIMAL(5, 2)"),
        ("first_amendment_score", "DECIMAL(5, 2)"),
        ("second_amendment_score", "DECIMAL(5, 2)"),
        ("property_rights_score", "DECIMAL(5, 2)"),
        ("due_process_score", "DECIMAL(5, 2)"),
    ]

    for col_name, col_type in new_columns:
        if col_name not in existing_columns:
            try:
                cursor.execute(f"ALTER TABLE trust_scores ADD COLUMN {col_name} {col_type}")
                print(f"Added column: trust_scores.{col_name}")
            except sqlite3.OperationalError:
                pass  # Column already exists

    motion_columns = {row[1] for row in cursor.execute("PRAGMA table_info(motions)")}
    for col_name in ("yes_count", "no_count"):
        if col_name not in motion_columns:
            cursor.execute(f"ALTER TABLE motions ADD COLUMN {col_name} INTEGER")
            print(f"Added column: motions.{col_name}")

    conn.commit()
    conn.close()


def init_db():
    """Initialize the database with schema."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    with open(SCHEMA_PATH) as f:
        schema = f.read()

    conn = get_connection()
    conn.executescript(schema)
    conn.commit()

    # Insert Flushing Township as primary
    cursor = conn.cursor()
    cursor.execute("""
        INSERT OR IGNORE INTO townships (name, county, state, is_primary)
        VALUES ('Flushing Township', 'Genesee', 'MI', TRUE)
    """)
    conn.commit()
    conn.close()

    # Run migrations for existing databases
    migrate_db()

    print(f"Database initialized at {DB_PATH}")


def dict_from_row(row):
    """Convert sqlite3.Row to dict."""
    if row is None:
        return None
    return dict(zip(row.keys(), row))


if __name__ == "__main__":
    init_db()
