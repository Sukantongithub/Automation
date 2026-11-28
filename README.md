# AI Task Automation Platform

Personal AI-powered task scheduler running on Qwen3-4B (Kaggle) + FastAPI + React.

## Project Structure

```
Automation/
├── frontend/        # React + Vite + TailwindCSS
├── backend/         # FastAPI + MongoDB
├── kaggle/          # Kaggle notebook scripts (Phase 3)
└── .github/
    └── workflows/   # GitHub Actions scheduler (Phase 4)
```

## Phase 1 Setup

### Prerequisites
- Node.js 18+
- Python 3.11+
- MongoDB (local) or MongoDB Atlas account

---

### Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv

# Activate (Windows)
venv\Scripts\activate

# Activate (Mac/Linux)
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Copy and configure environment
copy .env.example .env
# Edit .env with your values

# Run the backend
uvicorn app.main:app --reload --port 8000
```

Backend runs at: http://localhost:8000
API docs at:     http://localhost:8000/docs

---

### Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

Frontend runs at: http://localhost:5173

---

### Test the Backend

```bash
# Health check
curl http://localhost:8000/health

# Parse an instruction
curl -X POST http://localhost:8000/api/v1/tasks/parse \
  -H "Content-Type: application/json" \
  -d "{\"instruction\": \"Every day at 8 AM, search for fresher Java jobs in Chennai\"}"

# Create a task
curl -X POST http://localhost:8000/api/v1/tasks/ \
  -H "Content-Type: application/json" \
  -d "{
    \"instruction\": \"Every day at 8 AM search for jobs\",
    \"task_name\": \"Daily Job Search\",
    \"task_type\": \"search_jobs\",
    \"schedule\": {\"frequency\": \"daily\", \"time\": \"08:00\", \"timezone\": \"Asia/Kolkata\"},
    \"parameters\": {\"location\": \"Chennai\", \"experience\": \"fresher\", \"limit\": 10}
  }"

# List tasks
curl http://localhost:8000/api/v1/tasks/

# Dashboard stats
curl http://localhost:8000/api/v1/tasks/stats
```

---

## Environment Variables

| Variable                   | Description                          |
|----------------------------|--------------------------------------|
| `MONGODB_URL`              | MongoDB connection string            |
| `MONGODB_DB_NAME`          | Database name                        |
| `TELEGRAM_BOT_TOKEN`       | Telegram bot token from @BotFather   |
| `TELEGRAM_CHAT_ID`         | Your Telegram chat ID                |
| `KAGGLE_USERNAME`          | Kaggle account username              |
| `KAGGLE_KEY`               | Kaggle API key                       |
| `KAGGLE_KERNEL_SLUG`       | Kaggle notebook slug                 |
| `DEFAULT_TIMEZONE`         | Default timezone (Asia/Kolkata)      |
| `MAX_TASK_TIMEOUT_SECONDS` | Max task runtime in seconds (3600)   |

---

## Important Notes & Free-Tier Policy

The application is designed to operate within available free-tier limits for personal use. Actual execution capacity depends on the current quotas, GPU availability, and service policies of GitHub, Kaggle, Render, MongoDB Atlas, and other services. Free-tier limits and availability may change over time.

- Kaggle credentials and API keys must NEVER be committed to git
- Store all secrets in `.env` (backend) and GitHub Actions Secrets
- Task scheduling is approximate (±15 min) due to GitHub Actions timing and Kaggle startup
- Qwen3-4B runs only on Kaggle — NOT in the FastAPI backend
- Render free-tier services sleep after inactivity (first request may take 30–60s)

---

## Deployment Guide (Phase 7)

1. **MongoDB Atlas (Free Tier — 512 MB)**
   - Create a free M0 cluster, allow network access (`0.0.0.0/0` or Render IPs), and copy your `MONGODB_URL`.
   - Use `POST /api/v1/executions/cleanup?keep_days=30` periodically to stay under 512 MB.

2. **Backend on Render (`render.yaml`)**
   - Connect your GitHub repo to Render as a Blueprint or Web Service (`rootDir: backend`).
   - Set `MONGODB_URL`, `ALLOWED_ORIGINS` (your Vercel URL as JSON list, e.g. `["https://your-app.vercel.app"]`), `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, and `BACKEND_API_KEY`.

3. **Frontend on Vercel (`frontend/vercel.json`)**
   - Import the repo on Vercel with Root Directory set to `frontend`.
   - Set `VITE_API_BASE_URL` to your Render backend URL and `VITE_API_KEY` to match `BACKEND_API_KEY`.

4. **GitHub Actions Secrets**
   - Add `KAGGLE_USERNAME`, `KAGGLE_KEY`, `KAGGLE_KERNEL_SLUG`, `BACKEND_API_URL`, and `BACKEND_API_KEY` under **Settings → Secrets and variables → Actions**.
