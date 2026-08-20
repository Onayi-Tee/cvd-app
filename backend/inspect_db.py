import sqlite3

def inspect():
    conn = sqlite3.connect('cvd_app.db')
    cur = conn.cursor()
    cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = cur.fetchall()
    print('tables:', tables)
    for (name,) in tables:
        print('\nTABLE:', name)
        cur.execute(f"PRAGMA table_info({name})")
        for row in cur.fetchall():
            print(row)
    conn.close()

if __name__ == '__main__':
    inspect()
