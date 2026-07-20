#!/usr/bin/env python3
"""
Ollama Token Usage Dashboard (TUI)
- Shows hourly/daily/weekly token usage stats
- Beautiful terminal UI with rich library
- Run with: python3 dashboard.py [hourly|daily|weekly]
"""

import sqlite3
import sys
from datetime import datetime, timedelta
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich.layout import Layout
import os
import math

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ollama_usage.db')

def get_db_connection():
    return sqlite3.connect(DB_PATH)

def check_database():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM usage_log")
        count = cursor.fetchone()[0]
        conn.close()
        if count == 0:
            return False, "No data found. Make sure the logger is running."
        return True, f"Found {count} log entries"
    except Exception as e:
        return False, str(e)

def get_usage_stats(period='daily'):
    """Get token usage statistics for specified time period."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get summary data
    if period == 'hourly':
        query = '''
            SELECT 
                strftime('%Y-%m-%d %H:00', timestamp) as hour,
                model,
                COUNT(*) as requests,
                SUM(prompt_tokens) as prompt_total,
                SUM(completion_tokens) as completion_total,
                SUM(total_tokens) as total_sum,
                AVG(duration_ms) as avg_duration
            FROM usage_log 
            WHERE timestamp >= datetime('now', '-24 hours')
            GROUP BY hour, model
            ORDER BY hour DESC, total_sum DESC
        '''
    elif period == 'daily':
        query = '''
            SELECT 
                strftime('%Y-%m-%d', timestamp) as day,
                model,
                COUNT(*) as requests,
                SUM(prompt_tokens) as prompt_total,
                SUM(completion_tokens) as completion_total,
                SUM(total_tokens) as total_sum,
                AVG(duration_ms) as avg_duration
            FROM usage_log 
            WHERE timestamp >= datetime('now', '-7 days')
            GROUP BY day, model
            ORDER BY day DESC, total_sum DESC
        '''
    else:  # weekly
        query = '''
            SELECT 
                strftime('%Y-%W', timestamp) as week,
                model,
                COUNT(*) as requests,
                SUM(prompt_tokens) as prompt_total,
                SUM(completion_tokens) as completion_total,
                SUM(total_tokens) as total_sum,
                AVG(duration_ms) as avg_duration
            FROM usage_log 
            WHERE timestamp >= datetime('now', '-30 days')
            GROUP BY week, model
            ORDER BY week DESC, total_sum DESC
        '''
    
    cursor.execute(query)
    rows = cursor.fetchall()
    conn.close()
    return rows

def format_tokens(n):
    """Format number of tokens with commas."""
    if n is None:
        return "0"
    return f"{n:,}"

def create_dashboard(period='daily'):
    """Create the rich dashboard."""
    console = Console()
    
    # Check database
    has_data, msg = check_database()
    if not has_data:
        console.print(Panel.fit(msg, title="❌ No Data Available", border_style="red"))
        return
    
    # Get data
    stats = get_usage_stats(period)
    
    if not stats:
        console.print(Panel.fit("No usage data found for this period.", 
                              title="ℹ️ Empty Period", border_style="yellow"))
        return
    
    # Calculate totals
    total_requests = sum(row[2] for row in stats)
    total_prompt_tokens = sum(row[3] for row in stats)
    total_completion_tokens = sum(row[4] for row in stats)
    total_all_tokens = sum(row[5] for row in stats)
    
    # Create header
    period_labels = {'hourly': 'Last 24 Hours', 'daily': 'Last 7 Days', 'weekly': 'Last 30 Days'}
    title = Text(f"📊 Ollama Token Usage ({period_labels.get(period, 'Unknown')})")
    
    # Create summary panel
    summary_text = Text()
    summary_text.append("Total Requests: ", style="bold cyan")
    summary_text.append(f"{total_requests:,}\n", style="white")
    summary_text.append("Prompt Tokens: ", style="bold green")
    summary_text.append(format_tokens(total_prompt_tokens) + "\n", style="white")
    summary_text.append("Completion Tokens: ", style="bold yellow")
    summary_text.append(format_tokens(total_completion_tokens) + "\n", style="white")
    summary_text.append("Total Tokens: ", style="bold red")
    summary_text.append(format_tokens(total_all_tokens), style="white")
    
    console.print(Panel.fit(summary_text, title=title, border_style="blue"))
    
    # Create detailed table
    time_label = {'hourly': 'Hour', 'daily': 'Date', 'weekly': 'Week'}[period]
    
    table = Table(title=f"Detailed Usage - {period.upper()}")
    table.add_column(time_label, style="cyan", width=14)
    table.add_column("Model", style="magenta", width=20)
    table.add_column("Requests", justify="right", style="green")
    table.add_column("Prompt Tokens", justify="right", style="bright_green")
    table.add_column("Completion Tokens", justify="right", style="yellow")
    table.add_column("Total Tokens", justify="right", style="red bold")
    table.add_column("Avg Duration (ms)", justify="right", style="blue")
    
    for row in stats:
        time_period, model, requests, prompt_toks, completion_toks, total_toks, avg_dur = row
        table.add_row(
            str(time_period),
            model[:18] if model else "unknown",
            f"{requests}",
            format_tokens(prompt_toks),
            format_tokens(completion_toks),
            format_tokens(total_toks),
            f"{avg_dur:.1f}" if avg_dur else "0.0"
        )
    
    console.print(table)

if __name__ == '__main__':
    period = sys.argv[1] if len(sys.argv) > 1 else 'daily'
    if period not in ['hourly', 'daily', 'weekly']:
        print("Usage: python3 dashboard.py [hourly|daily|weekly]")
        sys.exit(1)
    
    create_dashboard(period)
