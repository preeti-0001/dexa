# Dexa — Digital Executive Assistant

> **Understand → Organize → Decide → Remember → Improve**

A full-stack AI-powered productivity assistant built with **React + FastAPI + MongoDB + LLaMA3 (via Ollama)**.

---

## Architecture

```
┌─────────────────┐   ┌──────────────────────────────────────────┐
│  Interface Layer│   │           Execution Engine Layer          │
│                 │   │  Scheduler  │  Adaptation  │  Strategy   │
│  Intent Router  │   │  Engine     │  Engine      │  Selector   │
│  Response Gen   │   └──────────────────────────────────────────┘
└────────┬────────┘                       │
         │              ┌─────────────────▼────────────────────┐
         │              │          Core Engine Layer            │
         └─────────────►│  Goal Engine │ Task Engine │ Persona │
                        └──────────────────────────────────────┘
                                          │
                        ┌─────────────────▼────────────────────┐
                        │            State Layer (MongoDB)      │
                        │  users │ goals │ tasks │ schedules   │
                        │  activity_logs │ personas             │
                        └──────────────────────────────────────┘
```

---

## Prerequisites

| Tool | Version | Install |
|------|---------|---------|
| Python | 3.11+ | [python.org](https://python.org) |
| Node.js | 18+ | [nodejs.org](https://nodejs.org) |
| MongoDB | 7.0+ | [mongodb.com](https://mongodb.com) |
| Ollama | Latest | [ollama.ai](https://ollama.ai) |

---

## Quick Start

### 1. Clone & setup

```bash
git clone 
cd dexa
```

### 2. Pull LLaMA3 via Ollama

```bash
# Install Ollama first from https://ollama.ai
ollama pull llama3
ollama serve   # Start Ollama server (runs on port 11434)
```

### 3. Start MongoDB

```bash
# macOS (Homebrew)
brew services start mongodb-community

# Ubuntu
sudo systemctl start mongod

# Or use Docker
docker run -d -p 27017:27017 --name mongo mongo:7
```

### 4. Backend setup

```bash
cd backend

# Copy env file
cp .env.example .env

# Create virtual environment
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Start server
uvicorn app.main:app --reload --port 8000
```

Backend runs at: **http://localhost:8000**  
API docs at: **http://localhost:8000/docs**

### 5. Frontend setup

```bash
cd frontend

# Install dependencies
npm install

# Start dev server
npm run dev
```

Frontend runs at: **http://localhost:5173**

---

## Features

### 🧠 Natural Language Chat (LLaMA3)
Talk to Dexa naturally:
- `"I'm tired"` → Switches to Recovery Mode, regenerates schedule
- `"Add task: Set up SLAM node"` → AI scores difficulty, infers type
- `"What should I do today?"` → Generates optimized daily schedule
- `"Done with SLAM task"` → Marks task complete, logs to activity
- `"I'm feeling energized"` → Activates Deep Work Mode

### 📋 Task Management
- Create tasks via form or natural language
- AI auto-scores **difficulty (1-10)** and **task type** (deep_work, admin, communication, review, creative)
- Subtask support
- Filter by status: pending, in_progress, completed, deferred
- Complete, defer, or delete tasks

### 🎯 Goal Management
- Long-term goals linked to tasks
- Priority levels (Critical → Someday)
- Clarity scoring
- Tag support for filtering

### 📅 Smart Scheduler (Execution Engine)
Four strategy modes:

| Mode | Trigger | Behavior |
|------|---------|----------|
| **Deep Work** | Energy ≥ 8, focused mood | 90-min focus blocks |
| **Recovery** | Energy ≤ 4 or tired | Light tasks, 45-min blocks |
| **Deadline** | Task due within 48h | Deadline tasks first |
| **Maintenance** | Default | Balanced mix |

- Constraint solving (no back-to-back heavy tasks)
- Auto-break insertion
- Time boxing per task type

### ⚡ Persona / Energy Tracking
- Real-time energy level (1-10)
- Mood inference (focused, tired, stressed, motivated)
- Auto mode switching
- Peak hour awareness

### 📊 Activity Log & Stats
- Immutable event log (every action recorded)
- Weekly breakdown charts
- Completion rate tracking
- Full timeline history

---

## API Endpoints

### Auth
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/auth/register` | Create account |
| POST | `/api/auth/login` | Login, get JWT |

### Chat (NLP)
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/chat` | Send message, get structured response |

### Tasks
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/tasks` | List tasks (optional `?status=pending`) |
| POST | `/api/tasks` | Create task (AI-scored) |
| PATCH | `/api/tasks/{id}` | Update task |
| DELETE | `/api/tasks/{id}` | Delete task |

### Goals
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/goals` | List goals |
| POST | `/api/goals` | Create goal |
| PATCH | `/api/goals/{id}` | Update goal |
| DELETE | `/api/goals/{id}` | Delete goal |

### Schedule
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/schedule/today` | Get or generate today's schedule |
| POST | `/api/schedule/regenerate` | Force regenerate |
| PATCH | `/api/schedule/block/{task_id}/complete` | Complete a time block |

### Persona
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/persona` | Get current persona state |
| PATCH | `/api/persona/energy` | Update energy level |

### Activity
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/activity` | Get activity log |
| GET | `/api/activity/stats` | Get aggregated stats |

---

## MongoDB Collections

| Collection | Purpose |
|------------|---------|
| `users` | Authentication, preferences |
| `goals` | Long-term objectives |
| `tasks` | Individual work items |
| `schedules` | Daily time-block plans |
| `activity_logs` | Immutable event journal |
| `personas` | Energy, mood, mode state |

---

## Environment Variables

```env
# Backend (.env)
MONGODB_URL=mongodb://localhost:27017
MONGODB_DB_NAME=dexa
SECRET_KEY=your-secret-key-change-in-production
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=10080
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3
```

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React 18 + Vite + Tailwind CSS |
| Animations | Framer Motion |
| State | Zustand |
| Charts | Recharts |
| Backend | FastAPI + Python 3.11 |
| Database | MongoDB (Motor async driver) |
| Auth | JWT (python-jose) |
| LLM | LLaMA3 via Ollama |
| Fonts | Syne (display) + DM Sans (body) + JetBrains Mono |

---

## Project Structure

```
dexa/
├── backend/
│   ├── app/
│   │   ├── api/routes/      # auth, chat, tasks, goals, misc
│   │   ├── core/            # config, security (JWT)
│   │   ├── db/              # MongoDB connection + indexes
│   │   ├── schemas/         # Pydantic models
│   │   ├── services/        # llm_service, scheduler, activity
│   │   └── main.py          # FastAPI app entry
│   ├── requirements.txt
│   └── .env.example
└── frontend/
    ├── src/
    │   ├── components/chat/  # ChatPanel
    │   ├── pages/            # Dashboard, Tasks, Goals, Schedule, Activity
    │   ├── lib/              # api.js, store.js (Zustand)
    │   └── styles/           # globals.css
    ├── package.json
    └── vite.config.js
```
