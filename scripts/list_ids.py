
import os
import psycopg2
from dotenv import load_dotenv

load_dotenv('d:/code/personal_projects/backend/.env')

try:
    conn = psycopg2.connect(os.getenv('DATABASE_URL'))
    cur = conn.cursor()
    cur.execute('SELECT DISTINCT "deviceId" FROM public.soc_data LIMIT 10')
    rows = cur.fetchall()
    print("DEVICE IDs:", [r[0] for r in rows])
except Exception as e:
    print("ERROR:", e)
finally:
    if 'conn' in locals() and conn: conn.close()
