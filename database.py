
import sqlite3

DATABASE = "ip_tracker.db"


def get_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def create_table():

    conn = get_connection()

    try:
        # USERS TABLE
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # SEARCH HISTORY TABLE
        conn.execute("""
            CREATE TABLE IF NOT EXISTS search_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                ip TEXT NOT NULL,
                country TEXT,
                city TEXT,
                region TEXT,
                isp TEXT,
                timezone TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                FOREIGN KEY (user_id)
                REFERENCES users(id)
                ON DELETE CASCADE
            )
        """)

        conn.commit()

    finally:
        conn.close()


# SAVE SEARCH HISTORY
def save_search_history(user_id, data):

    conn = get_connection()

    try:
        conn.execute("""
            INSERT INTO search_history
            (user_id, ip, country, city, region, isp, timezone)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            user_id,
            data.get("ip"),
            data.get("country"),
            data.get("city"),
            data.get("region"),
            data.get("isp"),
            data.get("timezone")
        ))

        conn.commit()

    finally:
        conn.close()

# GET SEARCH HISTORY
def get_search_history(user_id):

    conn = get_connection()

    try:
        history = conn.execute("""
            SELECT * FROM search_history
            WHERE user_id = ?
            ORDER BY created_at DESC
        """, (user_id,)).fetchall()

        return history

    finally:
        conn.close()

# DELETE SINGLE SEARCH RECORD
def delete_search_history(history_id, user_id):

    conn = get_connection()

    try:
        conn.execute("""
            DELETE FROM search_history
            WHERE id = ? AND user_id = ?
        """, (history_id, user_id))

        conn.commit()

    finally:
        conn.close()

# CLEAR ALL SEARCH HISTORY
def clear_search_history(user_id):

    conn = get_connection()

    try:
        conn.execute("""
            DELETE FROM search_history
            WHERE user_id = ?
        """, (user_id,))

        conn.commit()

    finally:
        conn.close()

if __name__ == "__main__":
    create_table()
    print("Database tables created successfully!")
