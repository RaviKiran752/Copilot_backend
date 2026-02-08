
import os
import psycopg2
from dotenv import load_dotenv

load_dotenv('d:/code/personal_projects/backend/.env')

try:
    conn = psycopg2.connect(os.getenv('DATABASE_URL'))
    cur = conn.cursor()
    cur.execute('SELECT * FROM public.soc_data LIMIT 1')
    row = cur.fetchone()
    print("RAW ROW:", row)
    
    # get col names
    colnames = [desc[0] for desc in cur.description]
    print("COLS:", colnames)
except Exception as e:
    print("ERROR:", e)
finally:
    if 'conn' in locals() and conn: conn.close()
