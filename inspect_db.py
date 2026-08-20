import sqlite3, os
path='cvd_app.db'
print('exists', os.path.exists(path), 'abs', os.path.abspath(path))
if os.path.exists(path):
    conn=sqlite3.connect(path)
    cur=conn.cursor()
    for tbl in ['patients','predictions','users']:
        try:
            cur.execute(f'PRAGMA table_info({tbl})')
            rows=cur.fetchall()
            print('TABLE',tbl,len(rows))
            for r in rows:
                print(r)
        except Exception as e:
            print('TABLE_ERR',tbl,e)
    conn.close()
