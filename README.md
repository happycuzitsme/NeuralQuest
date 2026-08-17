# NeuralQuest 🧠🎮

NeuralQuest is an interactive, AI-powered learning game. It integrates a **FastAPI backend** running local Socratic RAG (Retrieval-Augmented Generation) agents, a **Godot game engine client**, and a **secure code execution sandbox** for programming challenges.

---

## 🏗️ Architecture Overview

```mermaid
graph TD
    subgraph Godot Game Client
        PlayerController[Player Controller] -->|WASD & Interaction| QuizTerminal[Quiz Terminal UI]
        QuizTerminal -->|HTTP Request| NetworkManager[Network Manager]
    end

    subgraph FastAPI Backend
        API[main.py: FastAPI API]
        RAG[quiz_engine.py: Quiz Engine]
        Ingest[ingest.py: Vector Ingester]
        
        NetworkManager -->|POST /quiz| API
        NetworkManager -->|POST /sandbox/submit| API
        API --> RAG
        API --> Ingest
    end

    subgraph RAG Infrastructure
        Chroma[(ChromaDB Vector Store)]
        LLM[Ollama / HuggingFace Pipeline]
        
        RAG -->|Queries| Chroma
        RAG -->|Generates Prompt| LLM
        Ingest -->|Writes Embeddings| Chroma
    end

    subgraph Secure Code Sandbox
        SandboxDocker[Alpine Docker Sandbox]
        Validator[validator.py]
        
        API -->|Run Student Code| SandboxDocker
        SandboxDocker -->|Executes & Checks| Validator
    end
```

---

## 📁 Repository Structure

```
NeuralQuest/
│
├── .dockerignore               # Optimizes docker builds
├── .gitignore                  # Prevents committing caches, models, and DB files
├── docker-compose.yml          # Runs backend, ChromaDB, and Ollama together
├── README.md                   # Project overview and setup instructions
│
├── backend/                    # Python Backend (FastAPI, RAG, & PDF Ingestion)
│   ├── Dockerfile              # Container environment configuration
│   ├── requirements.txt        # Python dependency manifest
│   ├── main.py                 # API endpoints & application startup entry point
│   ├── ingest.py               # Vector database PDF chunking & embeddings builder
│   ├── quiz_engine.py          # Socratic QA Generation via local LLMs
│   └── syllabus_data/          # Storage folder for university PDFs/lecture notes
│
├── game-client/                # Godot Game Engine Project
│   ├── project.godot           # Godot project settings file
│   ├── scenes/                 # Game scenes (Menus, Worlds, Terminal UIs)
│   │   ├── MainMenu.tscn
│   │   ├── CampusWorld.tscn
│   │   └── QuizTerminal.tscn
│   ├── scripts/                # GDScript logic files
│   │   ├── NetworkManager.gd   # HTTP interface to backend API
│   │   └── PlayerController.gd # Player controls and world interactions
│   └── assets/                 # Graphics, fonts, sprites, and sounds
│
└── sandbox/                    # Secure Code Execution Sandbox
    ├── Dockerfile.sandbox      # Isolated environment for user-code evaluation
    └── validator.py            # Automated runner to assert user code correctness
```

---

## 🚀 Setup & Execution

### 1. Docker Compose (Full Stack)
To run the backend, ChromaDB, and Ollama together:
```bash
docker compose up --build
```
Once started:
- FastAPI will be accessible at: `http://localhost:8000`
- ChromaDB is accessible at: `http://localhost:8001`
- Ollama is accessible at: `http://localhost:11434`

*Note: If you run Ollama, pull a model (e.g. `ollama pull qwen2.5:0.5b`) for the backend to query it.*

### 2. Local Python Setup (Without Docker)
If you prefer running the backend manually on your host machine:
1. Create and source a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate
   ```
2. Install python dependencies:
   ```bash
   pip install -r backend/requirements.txt
   ```
3. Run PDF ingestion:
   ```bash
   python backend/ingest.py
   ```
4. Start the API server:
   ```bash
   uvicorn backend.main:app --reload
   ```

### 3. Godot Client
1. Open the [Godot Engine](https://godotengine.org/).
2. Import the project using `game-client/project.godot`.
3. Press **F5** to run the game client.

---

## 🔌 API Endpoints Reference

### `GET /health`
- **Description:** Verifies that the server and model configurations are healthy.
- **Response:** `{"status": "ok", "llm_type": "ollama|huggingface"}`

### `POST /ingest`
- **Description:** Processes any PDF syllabus documents added to `syllabus_data` and updates the ChromaDB vector database.
- **Response:** `{"status": "success", "message": "Ingested N pages..."}`

### `POST /quiz`
- **Description:** Queries the Socratic vector store to generate quiz questions (MCQ + Short Answer).
- **Body:**
  ```json
  {
    "query": "Generate a quiz about Stacks and Queues."
  }
  ```
- **Response:**
  ```json
  {
    "query": "Generate a quiz about Stacks and Queues.",
    "quiz": "...[Socratic questions & correct answers]..."
  }
  ```

### `POST /sandbox/submit`
- **Description:** Submits student code to be executed in the secure sandbox.
- **Body:**
  ```json
  {
    "language": "python",
    "code": "def solution(a, b):\n    return a + b",
    "test_cases": [
      {"inputs": [1, 2], "expected": 3},
      {"inputs": [10, -5], "expected": 5}
    ]
  }
  ```
- **Response:**
  ```json
  {
    "status": "success",
    "passed": true,
    "results": [...]
  }
  ```
