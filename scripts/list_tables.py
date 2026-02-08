
import os
import psycopg2
from dotenv import load_dotenv

load_dotenv('d:/code/personal_projects/backend/.env')

try:
    conn = psycopg2.connect(os.getenv('DATABASE_URL'))
    cur = conn.cursor()
    cur.execute("SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'")
    tables = cur.fetchall()
    print("TABLES:", tables)
except Exception as e:
    print("ERROR:", e)
finally:
    if 'conn' in locals() and conn: conn.close()
