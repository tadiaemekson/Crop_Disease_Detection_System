import os
import pymysql
import pymysql.cursors

DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_NAME = os.getenv("DB_NAME", "crop_disease_detection")

def get_db_connection():
    """
    Establishes and returns a new connection to the MySQL database.
    Uses DictCursor by default so that records are returned as dictionaries.
    """
    return pymysql.connect(
        host=DB_HOST,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME,
        cursorclass=pymysql.cursors.DictCursor,
        autocommit=True
    )

def check_db_health() -> bool:
    """
    Verifies that the backend can connect to the MySQL database.
    """
    try:
        conn = get_db_connection()
        with conn.cursor() as cursor:
            cursor.execute("SELECT 1")
        conn.close()
        return True
    except Exception as e:
        print(f"Database health check failed: {e}")
        return False
