import os
import pymysql

DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_NAME = os.getenv("DB_NAME", "crop_disease_detection")

def run_sql_script(conn, sql_file):
    with open(sql_file, "r", encoding="utf-8") as f:
        sql_content = f.read()
        
    # Split queries by semicolon (basic splitting)
    # We remove SQL comments first to prevent issues
    clean_lines = []
    for line in sql_content.splitlines():
        if line.strip().startswith("--") or line.strip().startswith("#"):
            continue
        clean_lines.append(line)
        
    clean_sql = "\n".join(clean_lines)
    queries = [q.strip() for q in clean_sql.split(";") if q.strip()]
    
    with conn.cursor() as cursor:
        for query in queries:
            try:
                cursor.execute(query)
            except Exception as e:
                print(f"Error executing query:\n{query}\nException: {e}")
                raise e

def main():
    print(f"Connecting to MySQL server at {DB_HOST} as {DB_USER}...")
    
    # Connect to MySQL server (without database)
    conn = pymysql.connect(
        host=DB_HOST,
        user=DB_USER,
        password=DB_PASSWORD,
        autocommit=True
    )
    
    try:
        with conn.cursor() as cursor:
            print(f"Creating database '{DB_NAME}' if it does not exist...")
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_NAME}")
            
        # Select the database
        conn.select_db(DB_NAME)
        
        # Execute schema
        schema_path = "database/schema.sql"
        print(f"Executing schema script: {schema_path}...")
        run_sql_script(conn, schema_path)
        
        print("\nDatabase initialized successfully!")
        
        # Verify populated treatments
        with conn.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) FROM treatments")
            count = cursor.fetchone()[0]
            print(f"Populated crop disease treatments: {count}")
            
    except Exception as e:
        print(f"\nCRITICAL: Failed to initialize database: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    main()
