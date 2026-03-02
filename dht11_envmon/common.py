import sqlite3
import json
import os
import logging

# --- Path Configuration ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Determine environment (Pi vs Dev)
if os.path.exists('/home/pi/dht11_envmon'):
    # Production / Pi
    DB_DIR = '/home/pi/dht11_envmon'
    LOG_DIR = '/var/log/dhtmon'
    THRESHOLD_PATH = '/etc/dhtmon/threshold.json'
else:
    # Development / Sandbox
    DB_DIR = os.path.join(BASE_DIR, 'data')
    LOG_DIR = os.path.join(BASE_DIR, 'logs')
    THRESHOLD_PATH = os.path.join(BASE_DIR, 'threshold.json')

# Ensure directories exist (for Dev)
if not os.path.exists(DB_DIR):
    try:
        os.makedirs(DB_DIR)
    except OSError:
        pass # Ignore if permission denied (e.g. on Pi if not root)

if not os.path.exists(LOG_DIR):
    try:
        os.makedirs(LOG_DIR)
    except OSError:
        pass

DB_PATH = os.path.join(DB_DIR, 'env.db')
LOG_FILE = os.path.join(LOG_DIR, 'alert.log')
LOCAL_THRESHOLD_PATH = os.path.join(BASE_DIR, 'threshold.json')

def get_db_connection():
    """Establishes a connection to the SQLite database."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initializes the database table."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS readings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts TEXT NOT NULL,
                temp REAL NOT NULL,
                hum REAL NOT NULL
            )
        ''')
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Database initialization error: {e}")

def load_thresholds():
    """Loads thresholds from the configuration file."""
    path = THRESHOLD_PATH
    if not os.path.exists(path):
        path = LOCAL_THRESHOLD_PATH
    
    try:
        if os.path.exists(path):
            with open(path, 'r') as f:
                return json.load(f)
    except Exception as e:
        logging.error(f"Failed to load thresholds: {e}")
    
    return {"temperature_max": 28.0, "humidity_max": 70.0}
