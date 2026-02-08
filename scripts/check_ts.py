
import os
import psycopg2
from dotenv import load_dotenv

load_dotenv('d:/code/personal_projects/backend/.env')

try:
    conn = psycopg2.connect(os.getenv('DATABASE_URL'))
    cur = conn.cursor()
    # Check max timestamp for the ID we are using
    cur.execute('SELECT MAX(ts) FROM public.soc_data WHERE "deviceId" = \'70E8C76B876822FE\'')
    row = cur.fetchone()
    print("MAX TS for 172A4650D6:", row)
except Exception as e:
    print("ERROR:", e)
finally:
    if 'conn' in locals() and conn: conn.close()
