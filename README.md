# Ollama Token Usage Logger & Dashboard

## Quick Start

### 1. Start the Logger Service (Background)
```bash
python3 logger.py &
```

### 2. Make Requests Through Logger
Instead of calling `localhost:11434`, use `localhost:8081`
Example:
```bash
curl -X POST http://localhost:8081/api/chat \
  -H "Content-Type: application/json" \
  -d '{"model": "qwen3.6:27b", "messages": [{"role": "user", "content": "Hello!"}]}'
```

### 3. View Stats in TUI Dashboard
```bash
# Last 7 days by day
python3 dashboard.py daily

# Last 24 hours by hour  
python3 dashboard.py hourly

# Last 30 days by week
python3 dashboard.py weekly
```

## How It Works
- `logger.py`: Runs as a proxy server that intercepts your Ollama API calls and logs token counts to SQLite database
- `dashboard.py`: Reads from the SQLite database and displays beautiful formatted tables with rich library
- Data persists in `ollama_usage.db` file

## Dependencies
- Python 3.12+
- Flask (for logger proxy)
- Rich (for TUI dashboard)

Install if needed:
```bash
pip3 install flask rich
```
