import sqlite3

try:
    conn = sqlite3.connect('finance_tracker.db')
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM categories")
    rows = cursor.fetchall()
    print(f"Total categories: {len(rows)}")
    for row in rows:
        print(row)
    conn.close()
except Exception as e:
    print(f"Error: {e}")
