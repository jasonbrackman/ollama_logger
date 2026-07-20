#!/usr/bin/env python3
"""
Ollama Token Usage Logger
- Runs as a background proxy between you and Ollama API
- Logs all token counts to SQLite database
- Start with: python3 logger.py
"""

import sqlite3
import time
import subprocess
from datetime import datetime, timedelta
import json
import os
from flask import Flask, request, Response, stream_with_context
from threading import Thread

DB_PATH = os.path.join(os.path.dirname(__file__), 'ollama_usage.db')

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS usage_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            model TEXT,
            prompt_tokens INTEGER DEFAULT 0,
            completion_tokens INTEGER DEFAULT 0,
            total_tokens INTEGER DEFAULT 0,
            duration_ms REAL DEFAULT 0,
            endpoint TEXT,
            status_code INTEGER DEFAULT 200
        )
    ''')
    conn.commit()
    conn.close()

app = Flask(__name__)

def log_usage(model, prompt_tokens, completion_tokens, total_tokens, duration_ms, endpoint='/api/chat', status_code=200):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO usage_log 
        (timestamp, model, prompt_tokens, completion_tokens, total_tokens, duration_ms, endpoint, status_code)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', (datetime.now(), model, prompt_tokens, completion_tokens, total_tokens, duration_ms, endpoint, status_code))
    conn.commit()
    conn.close()

@app.route('/api/chat', methods=['POST'])
def proxy_chat():
    try:
        data = request.get_json()
        model = data.get('model', 'unknown')
        
        # Forward request to Ollama
        start_time = time.time()
        response = subprocess.run(
            ['curl', '-s', 'http://localhost:11434/api/chat', 
             '-H', 'Content-Type: application/json',
             '-d', json.dumps(data)],
            capture_output=True, text=True, timeout=600
        )
        duration_ms = (time.time() - start_time) * 1000
        
        # Parse response for token counts
        try:
            result = json.loads(response.stdout)
            prompt_tokens = result.get('prompt_eval_count', 0)
            completion_tokens = result.get('eval_count', 0)
            total_tokens = prompt_tokens + completion_tokens
            
            log_usage(model, prompt_tokens, completion_tokens, total_tokens, duration_ms)
        except json.JSONDecodeError:
            pass
        
        return Response(response.stdout, status=response.returncode or 200, 
                       content_type='application/json')
        
    except Exception as e:
        return Response(str(e), status=500, content_type='text/plain')

if __name__ == '__main__':
    init_db()
    print("🚀 Ollama Logger Proxy running on http://localhost:8081")
    print("   → Send requests to localhost:8081 instead of 11434")
    app.run(host='0.0.0.0', port=8081, debug=False)
