import unittest
import sqlite3
import os
import tempfile
from datetime import datetime, timedelta
from unittest.mock import patch, MagicMock
import json

# We'll test the logger module's core functions without Flask server
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

class TestLoggerFunctions(unittest.TestCase):
    def setUp(self):
        self.test_db = tempfile.NamedTemporaryFile(suffix='.db', delete=False)
        self.test_db_path = self.test_db.name
        self.test_db.close()
    
    def tearDown(self):
        if os.path.exists(self.test_db_path):
            os.remove(self.test_db_path)
    
    def test_database_initialization(self):
        """Test that init_db creates the correct schema."""
        import logger
        original_db = logger.DB_PATH
        logger.DB_PATH = self.test_db_path
        logger.init_db()
        
        conn = sqlite3.connect(self.test_db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = cursor.fetchone()
        self.assertIsNotNone(tables)
        self.assertEqual(tables[0], 'usage_log')
        logger.DB_PATH = original_db
    
    def test_log_usage_record(self):
        """Test that logging creates a record with correct values."""
        import logger
        original_db = logger.DB_PATH
        logger.DB_PATH = self.test_db_path
        logger.init_db()
        
        logger.log_usage('test-model', 100, 50, 150, 250.5)
        
        conn = sqlite3.connect(self.test_db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM usage_log")
        row = cursor.fetchone()
        self.assertEqual(row[2], 'test-model')
        self.assertEqual(row[3], 100)  # prompt_tokens
        self.assertEqual(row[4], 50)   # completion_tokens
        self.assertEqual(row[5], 150)  # total_tokens
        logger.DB_PATH = original_db

class TestDashboardFunctions(unittest.TestCase):
    def setUp(self):
        self.test_db = tempfile.NamedTemporaryFile(suffix='.db', delete=False)
        self.test_db_path = self.test_db.name
        self.test_db.close()
        
        # Create test data
        import dashboard
        original_db = dashboard.DB_PATH
        dashboard.DB_PATH = self.test_db_path
        
        conn = sqlite3.connect(self.test_db_path)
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
        
        # Add sample data
        now = datetime.now()
        for i in range(10):
            timestamp = now - timedelta(days=i)
            cursor.execute('''INSERT INTO usage_log 
                (timestamp, model, prompt_tokens, completion_tokens, total_tokens, duration_ms, endpoint)
                VALUES (?, ?, ?, ?, ?, ?, ?)''',
                (timestamp, f'model_{i%3}', 100*(i+1), 200*(i+1), 300*(i+1), 500.0+i*10, '/api/chat'))
        
        conn.commit()
        conn.close()
        dashboard.DB_PATH = original_db
    
    def tearDown(self):
        if os.path.exists(self.test_db_path):
            os.remove(self.test_db_path)
    
    @patch('dashboard.DB_PATH')
    def test_check_database_has_data(self, mock_path):
        """Test database check with data present."""
        import dashboard
        original = dashboard.DB_PATH
        dashboard.DB_PATH = self.test_db_path
        
        has_data, msg = dashboard.check_database()
        self.assertTrue(has_data)
        self.assertIn("Found", msg)
        
        dashboard.DB_PATH = original
    
    def test_format_tokens(self):
        """Test token formatting with commas."""
        import dashboard
        self.assertEqual(dashboard.format_tokens(0), "0")
        self.assertEqual(dashboard.format_tokens(1234), "1,234")
        self.assertEqual(dashboard.format_tokens(1000000), "1,000,000")
        self.assertEqual(dashboard.format_tokens(None), "0")

if __name__ == '__main__':
    unittest.main()
