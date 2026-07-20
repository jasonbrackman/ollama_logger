"""Pytest configuration and shared fixtures."""
import pytest
import sqlite3
import tempfile
import os
from datetime import datetime, timedelta

@pytest.fixture
def sample_db():
    """Create a temporary database with sample data for testing."""
    db_path = tempfile.NamedTemporaryFile(suffix='.db', delete=False)
    db_path.close()
    
    conn = sqlite3.connect(db_path.name)
    cursor = conn.cursor()
    
    # Create table
    cursor.execute('''CREATE TABLE IF NOT EXISTS usage_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
        model TEXT,
        prompt_tokens INTEGER DEFAULT 0,
        completion_tokens INTEGER DEFAULT 0,
        total_tokens INTEGER DEFAULT 0,
        duration_ms REAL DEFAULT 0,
        endpoint TEXT,
        status_code INTEGER DEFAULT 200
    )''')
    
    # Add test data across multiple days and models
    now = datetime.now()
    test_data = [
        (now - timedelta(days=1), 'qwen3.6:27b', 500, 1500, 2000, 2500.0),
        (now - timedelta(days=1), 'llama3:8b', 300, 900, 1200, 1800.0),
        (now - timedelta(hours=6), 'qwen3.6:27b', 400, 1200, 1600, 2200.0),
        (now - timedelta(days=2), 'codellama:7b', 600, 1800, 2400, 3000.0),
        (now - timedelta(days=3), 'llama3:8b', 250, 750, 1000, 1500.0),
        (now - timedelta(weeks=1), 'qwen3.6:27b', 800, 2400, 3200, 4000.0),
    ]
    
    for ts, model, prompt, completion, total, duration in test_data:
        cursor.execute('''INSERT INTO usage_log 
            (timestamp, model, prompt_tokens, completion_tokens, total_tokens, duration_ms, endpoint)
            VALUES (?, ?, ?, ?, ?, ?, ?)''',
            (ts, model, prompt, completion, total, duration, '/api/chat'))
    
    conn.commit()
    conn.close()
    
    yield db_path.name
    
    # Cleanup
    if os.path.exists(db_path.name):
        os.remove(db_path.name)

@pytest.fixture
def empty_db():
    """Create an empty database for testing."""
    db_path = tempfile.NamedTemporaryFile(suffix='.db', delete=False)
    db_path.close()
    
    conn = sqlite3.connect(db_path.name)
    cursor = conn.cursor()
    cursor.execute('''CREATE TABLE IF NOT EXISTS usage_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
        model TEXT,
        prompt_tokens INTEGER DEFAULT 0,
        completion_tokens INTEGER DEFAULT 0,
        total_tokens INTEGER DEFAULT 0,
        duration_ms REAL DEFAULT 0,
        endpoint TEXT,
        status_code INTEGER DEFAULT 200
    )''')
    conn.commit()
    conn.close()
    
    yield db_path.name
    
    if os.path.exists(db_path.name):
        os.remove(db_path.name)

@pytest.fixture
def db_connection(sample_db):
    """Provide a database connection to the sample DB."""
    conn = sqlite3.connect(sample_db)
    yield conn
    conn.close()
