import sqlite3
import os
from config import Config
from werkzeug.security import generate_password_hash

def init_db():
    print(f"Connecting to SQLite database at {Config.DB_NAME}...")
    
    # If the file exists, we could optionally remove it to start fresh
    # if os.path.exists(Config.DB_NAME):
    #     os.remove(Config.DB_NAME)
        
    db = sqlite3.connect(Config.DB_NAME)
    cursor = db.cursor()

    print("Creating Database Schema...")
    with open('schema.sql', 'r') as f:
        schema = f.read()
        
    cursor.executescript(schema)

    print("Inserting admin user...")
    admin_hash = generate_password_hash('admin123')
    
    # Check if admin exists first
    cursor.execute("SELECT id FROM users WHERE username='admin'")
    if not cursor.fetchone():
        cursor.execute("""
            INSERT INTO users (username, password_hash, role) 
            VALUES ('admin', ?, 'admin')
        """, (admin_hash,))
    else:
        cursor.execute("UPDATE users SET password_hash=? WHERE username='admin'", (admin_hash,))
    
    # Optionally load test data
    try:
        with open('test_data.sql', 'r') as f:
            test_data = f.read()
            for statement in test_data.split(';'):
                if statement.strip() and not statement.strip().startswith('--'):
                    cursor.execute(statement)
        print("Inserted test data.")
    except Exception as e:
        print(f"Error inserting test data: {e}")

    db.commit()
    cursor.close()
    db.close()
    print("Database initialized successfully!")

if __name__ == '__main__':
    init_db()
