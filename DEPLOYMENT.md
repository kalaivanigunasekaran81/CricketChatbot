# Deployment Guide 🚀

This guide covers different deployment options for the Cricket Chatbot application.

## Prerequisites

- Docker and Docker Compose installed
- OR a server with Python 3.12+, uv, and Ollama installed

## Option 1: Docker Compose (Recommended)

The easiest way to deploy the entire stack (Ollama + Chatbot).

### Steps:

1. **Clone the repository**:
   ```bash
   git clone <repo-url>
   cd CricketChatbot
   ```

2. **Create environment file** (optional):
   ```bash
   cp .env.example .env
   # Edit .env with your credentials
   ```

3. **Ensure FAISS index exists**:
   ```bash
   # If you haven't ingested data yet:
   uv run python ingest.py
   ```

4. **Start services**:
   ```bash
   docker-compose up -d
   ```

5. **Pull the TinyLlama model** (if not already done):
   ```bash
   docker exec cricket-chatbot-ollama ollama pull tinyllama
   ```

6. **Access the application**:
   - Web UI: http://localhost:8000
   - API: http://localhost:8000/chat

### Stop services:
```bash
docker-compose down
```

### View logs:
```bash
docker-compose logs -f chatbot
docker-compose logs -f ollama
```

## Option 2: Docker (Single Container)

For deploying just the chatbot (requires external Ollama service).

### Build:
```bash
docker build -t cricket-chatbot .
```

### Run:
```bash
docker run -d \
  -p 8000:8000 \
  -v $(pwd)/faiss_index:/app/faiss_index \
  -v $(pwd)/templates:/app/templates \
  -v $(pwd)/static:/app/static \
  -e OLLAMA_BASE_URL=http://host.docker.internal:11434 \
  -e API_USERNAME=admin \
  -e API_PASSWORD=password123 \
  -e API_KEY=cricket-secret-key-123 \
  --name cricket-chatbot \
  cricket-chatbot
```

## Option 3: Cloud Deployment

### Railway

1. **Create `railway.json`**:
   ```json
   {
     "$schema": "https://railway.app/railway.schema.json",
     "build": {
       "builder": "DOCKERFILE",
       "dockerfilePath": "Dockerfile"
     },
     "deploy": {
       "startCommand": "uv run uvicorn main:app --host 0.0.0.0 --port $PORT",
       "restartPolicyType": "ON_FAILURE",
       "restartPolicyMaxRetries": 10
     }
   }
   ```

2. **Deploy via Railway CLI**:
   ```bash
   railway login
   railway init
   railway up
   ```

### Render

1. Create a new **Web Service**
2. Connect your GitHub repository
3. Build command: `curl -LsSf https://astral.sh/uv/install.sh | sh && uv sync`
4. Start command: `uv run uvicorn main:app --host 0.0.0.0 --port $PORT`
5. Add environment variables from `.env.example`

### Heroku

1. **Create `Procfile`**:
   ```
   web: uv run uvicorn main:app --host 0.0.0.0 --port $PORT
   ```

2. **Deploy**:
   ```bash
   heroku create cricket-chatbot
   heroku config:set API_USERNAME=admin API_PASSWORD=password123 API_KEY=secret
   git push heroku main
   ```

**Note**: For cloud deployments, you'll need to:
- Use a cloud-based Ollama service (like [Ollama Cloud](https://ollama.com/cloud)) or
- Deploy Ollama separately and update `OLLAMA_BASE_URL`
- Ensure FAISS index is included in deployment or regenerated on startup

## Option 4: Manual Server Deployment

### On Ubuntu/Debian:

1. **Install dependencies**:
   ```bash
   # Install Python 3.12
   sudo apt update
   sudo apt install python3.12 python3.12-venv

   # Install uv
   curl -LsSf https://astral.sh/uv/install.sh | sh

   # Install Ollama
   curl -fsSL https://ollama.com/install.sh | sh
   ```

2. **Setup application**:
   ```bash
   git clone <repo-url>
   cd CricketChatbot
   uv sync
   uv run python ingest.py
   ```

3. **Start Ollama**:
   ```bash
   ollama serve &
   ollama pull tinyllama
   ```

4. **Run application** (with systemd service):
   
   Create `/etc/systemd/system/cricket-chatbot.service`:
   ```ini
   [Unit]
   Description=Cricket Chatbot
   After=network.target

   [Service]
   Type=simple
   User=www-data
   WorkingDirectory=/path/to/CricketChatbot
   Environment="PATH=/root/.cargo/bin:/usr/local/bin:/usr/bin:/bin"
   ExecStart=/root/.cargo/bin/uv run uvicorn main:app --host 0.0.0.0 --port 8000
   Restart=always

   [Install]
   WantedBy=multi-user.target
   ```

   Enable and start:
   ```bash
   sudo systemctl enable cricket-chatbot
   sudo systemctl start cricket-chatbot
   ```

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `API_USERNAME` | `admin` | Basic auth username |
| `API_PASSWORD` | `password123` | Basic auth password |
| `API_KEY` | `cricket-secret-key-123` | API key for /chat endpoint |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama service URL |

## Security Notes

⚠️ **Important**: Change default credentials before deploying to production!

1. Use strong passwords and API keys
2. Enable HTTPS (use nginx/caddy as reverse proxy)
3. Restrict CORS origins in production
4. Consider rate limiting
5. Keep dependencies updated

## Troubleshooting

### Ollama connection issues:
- Verify Ollama is running: `curl http://localhost:11434/api/tags`
- Check firewall settings
- For Docker: ensure services are on same network

### FAISS index missing:
- Run `uv run python ingest.py` before starting the app
- Ensure `faiss_index/` directory is mounted/copied

### Port conflicts:
- Change port in `docker-compose.yml` or startup command
- Update frontend API calls if needed


