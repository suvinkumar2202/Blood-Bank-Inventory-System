import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'super-secret-key-change-in-production'
    
    # SQLite Database Config
    BASE_DIR = os.path.abspath(os.path.dirname(__file__))
    DB_NAME = os.environ.get('DB_NAME') or os.path.join(BASE_DIR, 'bloodbank.db')
