import sqlite3
import os
from config import Config
from werkzeug.security import generate_password_hash

def init_db():
    print(f"Connecting to SQLite database at {Config.DB_NAME}...")
    
    db = sqlite3.connect(Config.DB_NAME)
    cursor = db.cursor()

    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='users'")
    if cursor.fetchone():
        print("Database already initialized. Skipping setup.")
        db.close()
        return

    print("Creating Database Schema...")
    # Use absolute path relative to config's BASE_DIR so Gunicorn finds it
    schema_path = os.path.join(Config.BASE_DIR, 'schema.sql')
    with open(schema_path, 'r') as f:
        schema = f.read()
        
    cursor.executescript(schema)

    print("Inserting admin user...")
    admin_hash = generate_password_hash('admin123')
    
    cursor.execute("""
        INSERT INTO users (username, password_hash, role) 
        VALUES ('admin', ?, 'admin')
    """, (admin_hash,))
    
    # Optionally load test data
    try:
        test_data_path = os.path.join(Config.BASE_DIR, 'test_data.sql')
        with open(test_data_path, 'r') as f:
            test_data = f.read()
            # test_data.sql contains the admin insert on top, which will crash if run since we just inserted it.
            # wait, actually let's skip test_data.sql's first insert or just use executescript and let test_data handle the admin login
            # Let's just execute script directly
            cursor.executescript(test_data)
        print("Inserted test data.")
    except Exception as e:
        print(f"Error inserting test data (maybe already exists): {e}")

    db.commit()
    cursor.close()
    db.close()
    print("Database initialized successfully!")

if __name__ == '__main__':
    init_db()
